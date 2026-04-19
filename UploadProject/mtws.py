#!/usr/bin/env python3

# We use port 8000. Access: http://127.0.0.1:8000
# COMP 2322 Computer Networking WU Peihang 24108869D
# Multi thread web server. HTTP protocol, socket programming, TCP connection.


import socket
import threading  # multi thread: processing multiple clients
import os
import time       # used for cache verification
import calendar
import logging    # log is used to record the requirements from client side
from datetime import datetime # Timestamp formatting
from email.utils import formatdate, parsedate   #HTTP date format converting
import mimetypes   # file sort identification
import sys

# logging: webserver logger: record every HTTP request to log files and console
 
class WebServerLogger:
    def __init__(self, log_file="server.log"):   # server.log is the default file
        logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s',
            # config the log system
            handlers=[logging.FileHandler(log_file), logging.StreamHandler(sys.stdout)])
            # FileHandler writes log content into the file, StreamHandler outputs the log to console 
        self.logger = logging.getLogger(__name__)
    def log_request(self, client_ip, request_file, status_code):
        self.logger.info(f"{client_ip} | {datetime.now():%Y-%m-%d %H:%M:%S} | {request_file} | {status_code}")

# HTTP Request
class HTTPRequest:
    def __init__(self, data):
        self.method = self.path = self.version = None
        # GET, /index.html, HTTP/1.1
        self.headers = {}   # save all request heads
        if not data: return
        lines = data.split('\r\n')
        if lines:
            parts = lines[0].split()   # resolve request lines
            if len(parts) >= 3:
                self.method, self.path, self.version = parts[0], parts[1], parts[2]
        for line in lines[1:]:          # resolve request heads
            if not line: break
            if ':' in line:
                k, v = line.split(':', 1)
                self.headers[k.strip()] = v.strip()

    def get_header(self, name): return self.headers.get(name)

# HTTP response: construst HTTP response and send to browser
class HTTPResponse:
    def __init__(self):
        self.status_code = 200           # HTTP status code
        self.status_text = "OK"          # status description
        self.headers = {}                # response head
        self.body = b""                  # response body in binary

    def set_status(self, code, text): self.status_code, self.status_text = code, text
    def set_header(self, k, v): self.headers[k] = v
    def set_body(self, body):
        self.body = body if isinstance(body, bytes) else body.encode()
        self.set_header('Content-Length', str(len(self.body)))
    def to_bytes(self):
        lines = [f"HTTP/1.1 {self.status_code} {self.status_text}"]
        lines.extend(f"{k}: {v}" for k, v in self.headers.items())
        lines.append("")
        return "\r\n".join(lines).encode() + b"\r\n" + self.body

# Web Server main class: initialize the server configrations
class WebServer:
    def __init__(self, host='127.0.0.1', port=8000, root_dir='www'):
        self.host, self.port, self.root_dir = host, port, os.path.abspath(root_dir)
        self.server_socket = None                         # socket for server
        self.logger = WebServerLogger()                   # record the log
        self.running = False                              # running status sign
        os.makedirs(self.root_dir, exist_ok=True)         # create root index

    def start(self):

        # create TCP socket
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        # address reusing is allowed to prevent the port to be occupied
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        # binding to the address and port 
        self.server_socket.bind((self.host, self.port))
        # listen started: maximum waiting queue is 5 
        self.server_socket.listen(5)
        self.running = True
        print(f"Server started on {self.host}:{self.port}")
        print(f"Root directory: {self.root_dir}")
        
        while self.running:       # main loop: accept the connection
            #Multi-thread handling mechanism， fulfilling the requirement of concurrent access
            try:
                client_socket, addr = self.server_socket.accept()
                # create new threads for every client 
                print(f"New connection from {addr[0]}:{addr[1]}")
                threading.Thread(target=self.handle_client, args=(client_socket, addr), daemon=True).start()
            except: pass

    # handle the client's connection:
    # receive client's HTTP request in loops
    # each time the maximum acceptation is 4096 bytes
    # when finished handling requests, close the connection
    def handle_client(self, client_socket, addr):
        client_ip = addr[0]
        try:
            while True:
                data = client_socket.recv(4096).decode('utf-8', errors='ignore')
                if not data: break          # client will close the connection
                if self.handle_request(client_socket, addr, data): break
        except: pass
        finally:
            client_socket.close()
            print(f"Connection closed: {client_ip}")

    # handle single requests: 
    def handle_request(self, client_socket, addr, data):
        client_ip = addr[0]
        try:
            req = HTTPRequest(data)     # resolve the requests
            if not req.method:          # invalid requests
                self.send_error(client_socket, 400, "Bad Request")
                self.logger.log_request(client_ip, "INVALID", 400)
                return True

            resp = HTTPResponse()          # create a response object
            if req.method == "GET":        # handle GET requests
                close_conn = self.handle_get(req, resp)
            elif req.method == "HEAD":     # handle HEAD requests
                close_conn = self.handle_head(req, resp)
            else:                          # if we can not support the method:
                resp.set_status(400, "Bad Request")
                resp.set_body("Unsupported method")
                resp.set_header('Connection', 'close')
                close_conn = True

            self.logger.log_request(client_ip, req.path, resp.status_code)
            client_socket.sendall(resp.to_bytes())         # send a response
            return close_conn
        except Exception as e:
            print(f"Error: {e}")
            self.send_error(client_socket, 500, "Internal Server Error")
            return True

    def get_file_path(self, path):
        print(f"[DEBUG] get_file_path received: {path}")
        
        # Firstly, tackling empty path or root path
        if not path or path == '/':
            path = '/index.html'
        
        # remove the checking parameter
        if '?' in path:
            path = path.split('?')[0]
        
        # Safety check: check dictionary traversal attack: before normalization
        # check if the path contains '..'
        if '..' in path:
            print(f"[SECURITY] Blocked directory traversal: {path}")
            return None, 403
        
        # remove the '/' in the beginning
        if path.startswith('/'):
            path = path[1:]
        
        # use 'join' to construct the file path
        file_path = os.path.join(self.root_dir, path)
        
        # if this is a index, try to find index.html
        if os.path.isdir(file_path):
            file_path = os.path.join(file_path, 'index.html')
        
        # get the absolute path and conduct safety check.
        abs_path = os.path.abspath(file_path)
        if not abs_path.startswith(self.root_dir):
            print(f"[SECURITY] Blocked path outside root: {abs_path}")
            return None, 403
        
        if os.path.isfile(abs_path):
            return abs_path, None
        return None, 404
    
    # handle GET requests, return the file content
    def handle_get(self, req, resp):
        
        file_path, err = self.get_file_path(req.path)
        print(f"[DEBUG] handle_get: err={err}, file_path={file_path}")
        
        # handle error cases: ensure the environment will be safe
        if err == 403:
            resp.set_status(403, "Forbidden")
            resp.set_body("403 Forbidden - Directory traversal detected")
            return self.connection_policy(req, resp)
        if err == 404:
            resp.set_status(404, "Not Found")
            resp.set_body("404 Not Found - The requested file was not found")
            return self.connection_policy(req, resp)
        
        try:
            stat = os.stat(file_path)         # get the file information
            last_modified = stat.st_mtime     # latest modified time
            
            # check If-Modified-Since  conditional request: for cache verification
            if_modified = req.get_header("If-Modified-Since")
            if if_modified:
                try:
                # resolve the If-Modified-Since time（use calendar.timegm to tackle GMT time）
                    if_time = parsedate(if_modified)
                    if if_time:
                        if_timestamp = calendar.timegm(if_time)

                        # If the file is not revised, (file time<=request time, 1 second difference is allowed)
                        if last_modified <= if_timestamp + 1:
                            resp.set_status(304, "Not Modified")
                            resp.body = b""
                            resp.set_header('Date', formatdate(time.time(), usegmt=True))
                            return self.connection_policy(req, resp)
                except: pass

            # read the file content
            with open(file_path, 'rb') as f:
                content = f.read()
            
            # set success response
            resp.set_status(200, "OK")
            resp.set_body(content)
            resp.set_header('Content-Type', mimetypes.guess_type(file_path)[0] or 'application/octet-stream')
            resp.set_header('Last-Modified', formatdate(last_modified, usegmt=True))
            resp.set_header('Date', formatdate(time.time(), usegmt=True))
            return self.connection_policy(req, resp)
            

        except Exception as e:
            print(f"Error: {e}")
            resp.set_status(500, "Internal Server Error")
            resp.set_body("500 Internal Server Error")
            resp.set_header('Connection', 'close')
            return True

       
    # 200 OK: success, return file content
    # 304 Not Modified: file is not modified, use the cache
    # 403 Forbidden: access is blocked, index taversal
    # 404 Not Found: the file does not exist
    # 500 Server Error: internal errors inside the server        

    def handle_head(self, req, resp):
        # Handle head requests. Only return the response head, 
        # do not return the file content
        # check if the client contains the file, get the file size

        file_path, err = self.get_file_path(req.path)
        
        if err == 403:
            resp.set_status(403, "Forbidden")
            resp.body = b""
            return self.connection_policy(req, resp)
        if err == 404:
            resp.set_status(404, "Not Found")
            resp.body = b""
            return self.connection_policy(req, resp)
        
        try:
            stat = os.stat(file_path)
            if_modified = req.get_header("If-Modified-Since")
            if if_modified:
                try:
                    if_time = parsedate(if_modified)
                    if if_time:
                        if_timestamp = calendar.timegm(if_time)
                        if stat.st_mtime <= if_timestamp + 1:
                            resp.set_status(304, "Not Modified")
                            resp.body = b""
                            resp.set_header('Date', formatdate(time.time(), usegmt=True))
                            return self.connection_policy(req, resp)
                except: pass
            
            resp.set_status(200, "OK")
            resp.set_header('Content-Type', mimetypes.guess_type(file_path)[0] or 'application/octet-stream')
            resp.set_header('Content-Length', str(stat.st_size))
            resp.set_header('Last-Modified', formatdate(stat.st_mtime, usegmt=True))
            resp.set_header('Date', formatdate(time.time(), usegmt=True))
            resp.body = b""
            return self.connection_policy(req, resp)
        except:
            resp.set_status(500, "Internal Server Error")
            resp.body = b""
            resp.set_header('Connection', 'close')
            return True

    def connection_policy(self, req, resp):
        # whether keep the TCP connection:

        conn = req.get_header("Connection")
        if conn and conn.lower() == "close":
            resp.set_header('Connection', 'close')
            return True              # close the connection
        elif req.version == "HTTP/1.1":
            resp.set_header('Connection', 'keep-alive')
            return False             # keep the connection: it can be reused
        else:
            resp.set_header('Connection', 'close')
            return True

    def send_error(self, client_socket, code, text):

        # if meet up with error cases: send an error interface
        resp = HTTPResponse()
        resp.set_status(code, text)
        resp.set_body(f"{code} {text}")
        resp.set_header('Content-Type', 'text/html')
        resp.set_header('Connection', 'close')
        client_socket.sendall(resp.to_bytes())

    def stop(self):       # stop the server
        self.running = False
        if self.server_socket:
            self.server_socket.close()

def main():

    # main function: serves as the program entrnace,
    # create the server and start.

    server = WebServer('127.0.0.1', 8000, 'www')
    # you can use the browser to access

    try:
        server.start()
    except KeyboardInterrupt:
        print("\nShutting down...")
        server.stop()

if __name__ == '__main__':
    main()