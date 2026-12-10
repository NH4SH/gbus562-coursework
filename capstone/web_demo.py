"""Loopback-only browser UI for the existing Crew Handoff Drafts prototype."""
import argparse
import asyncio
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import webbrowser

import handoff

HERE = Path(__file__).resolve().parent


def read_log(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


class Demo:
    def __init__(self, live=False):
        self.live = live
        self.records = json.loads((HERE / 'records.json').read_text())
        pilot = read_log(HERE / 'runs/log.jsonl')
        week7 = read_log(HERE.parent / 'week-07/runs/compare.jsonl')
        chosen = [
            ('pine', 'Confirmed work', 'PINE', 'Original capstone log', pilot),
            ('cedar', 'Proposed date', 'CEDAR', 'Original capstone log', pilot),
            ('birch-held', 'Held response', 'BIRCH', 'Original capstone log', pilot),
            ('birch-retest', 'Later retest', 'BIRCH', 'Week 7 comparison log', week7),
        ]
        self.examples = {}
        for key, title, job, source, rows in chosen:
            row = next(r for r in rows if r['input']['job_id'] == job
                       and r['input'].get('guarded', r['model'] == handoff.MODEL))
            self.examples[key] = {
                'id': key, 'title': title, 'job': job, 'source': source,
                'request': row['input']['request'], 'output': row['output'],
                'timestamp': row['timestamp'], 'model': row['model'],
                'records': self.records[job]
            }

    def run(self, key, mode):
        ex = self.examples[key]
        if mode == 'saved':
            draft = handoff.read_reply(json.dumps(ex['output']))
            draft = handoff.enforce_approved_work(handoff.enforce_date(draft, ex['records']), ex['records'])
            return {'output': draft, 'source': ex['source'], 'timestamp': ex['timestamp'],
                    'model': ex['model'], 'mode': 'saved'}
        if mode != 'live' or not self.live:
            raise ValueError('Live mode was not enabled')
        from anthropic import Anthropic

        async def lookup():
            async with handoff.JobRecords() as store:
                return await store.get(ex['job'])

        records = asyncio.run(lookup())
        with Anthropic(timeout=35, max_retries=0) as client:
            draft, receipt = handoff.draft_job(client, ex['job'], ex['request'], records, guarded=True)
        return {'output': draft, 'source': 'New model call', 'timestamp': receipt['timestamp'],
                'model': receipt['model'], 'mode': 'live', 'seconds': receipt['seconds']}


def handler(demo, port):
    origin = f'http://127.0.0.1:{port}'

    class Handler(BaseHTTPRequestHandler):
        def reply(self, status, data, mime='application/json'):
            payload = data if isinstance(data, bytes) else json.dumps(data).encode('utf-8')
            self.send_response(status)
            self.send_header('Content-Type', mime)
            self.send_header('Content-Length', str(len(payload)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('X-Frame-Options', 'DENY')
            self.end_headers()
            self.wfile.write(payload)

        def right_host(self):
            return self.headers.get('Host') == f'127.0.0.1:{port}'

        def do_GET(self):
            if not self.right_host():
                return self.reply(403, {'error': 'Use the printed loopback address'})
            if self.path == '/':
                return self.reply(200, (HERE / 'web_demo.html').read_bytes(), 'text/html; charset=utf-8')
            if self.path == '/api/examples':
                examples = [{k: v for k, v in ex.items() if k != 'output'} for ex in demo.examples.values()]
                return self.reply(200, {'examples': examples, 'live': demo.live})
            return self.reply(404, {'error': 'Not found'})

        def do_POST(self):
            if (not self.right_host() or self.headers.get('Origin') != origin
                    or self.headers.get_content_type() != 'application/json'):
                return self.reply(403, {'error': 'Use this app in a local browser'})
            if self.path != '/api/run':
                return self.reply(404, {'error': 'Not found'})
            try:
                size = int(self.headers.get('Content-Length', '0'))
                if not 0 < size <= 1024:
                    raise ValueError()
                req = json.loads(self.rfile.read(size))
                if not isinstance(req, dict) or set(req) != {'example', 'mode'}:
                    raise ValueError()
                if not isinstance(req['example'], str) or req['example'] not in demo.examples:
                    raise ValueError()
                if req['mode'] not in ('saved', 'live') or (req['mode'] == 'live' and not demo.live):
                    raise ValueError()
            except (ValueError, TypeError):
                return self.reply(400, {'error': 'Choose a preloaded example and an enabled mode'})
            try:
                return self.reply(200, demo.run(req['example'], req['mode']))
            except handoff.ProviderStageError as exc:
                return self.reply(502, {'error': f'Model {exc.stage} failed ({exc.kind}). Saved examples still work.'})
            except Exception as exc:
                return self.reply(500, {'error': f'Run failed ({type(exc).__name__}). Saved examples still work.'})

    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--live', action='store_true', help='enable billable requests on explicit button clicks')
    parser.add_argument('--no-browser', action='store_true')
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error('choose a port between 1 and 65535')
    if args.live and not os.environ.get('ANTHROPIC_API_KEY'):
        parser.error('set ANTHROPIC_API_KEY privately before enabling live mode')
    with HTTPServer(('127.0.0.1', args.port), handler(Demo(args.live), args.port)) as server:
        url = f'http://127.0.0.1:{args.port}'
        print(f'Crew Handoff Drafts: {url}', flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    main()
