#!/usr/bin/env python3
"""
Simple HTTP server to serve the frontend files on port 3000
This allows proper CORS handling and avoids file:// protocol issues.
"""

import http.server
import socketserver
import os
import mimetypes
from pathlib import Path

PORT = 3000
FRONTEND_DIR = os.path.join(os.path.dirname(__file__), 'frontend')

class FrontendHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=FRONTEND_DIR, **kwargs)
    
    def end_headers(self):
        # Add CORS headers to allow requests to the Flask backend
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        super().end_headers()
    
    def do_GET(self):
        # Serve index.html for root path
        if self.path == '/':
            self.path = '/index.html'
        return super().do_GET()
    
    def log_message(self, format, *args):
        print(f"[Frontend] {format % args}")

if __name__ == "__main__":
    # Ensure FRONTEND_DIR exists
    if not os.path.exists(FRONTEND_DIR):
        print(f"ERROR: Frontend directory not found at {FRONTEND_DIR}")
        exit(1)
    
    with socketserver.TCPServer(("", PORT), FrontendHTTPRequestHandler) as httpd:
        print("=" * 60)
        print(f"Frontend Server started on http://127.0.0.1:{PORT}")
        print(f"Serving files from: {FRONTEND_DIR}")
        print("=" * 60)
        print("\nPress Ctrl+C to stop the server")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n✓ Server stopped")

