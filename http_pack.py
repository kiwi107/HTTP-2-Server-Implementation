from urllib.parse import parse_qs
import struct
from typing import List, Tuple, Dict
import zlib
from collections import deque
from hpack import Decoder, Encoder
from bitarray import bitarray
import re




def create_settings_frame():
    # Frame header
    length = b'\x00\x00\x1E'  # 30 bytes payload (6 settings * 6 bytes each)
    frame_type = b'\x04'      # SETTINGS frame type
    flags = b'\x00'           # No flags
    stream_id = b'\x00\x00\x00\x00'  # Stream ID is always 0 for SETTINGS

    payload = (
        b'\x00\x01\x00\x00\x00\x00'  # SETTINGS_HEADER_TABLE_SIZE = 0 (empty dynamic table)
        b'\x00\x02\x00\x00\x00\x01'  # SETTINGS_ENABLE_PUSH = 1 (default, 0 to disable push, valid values: 0 or 1)
        b'\x00\x03\x00\x00\x00\x64'  # SETTINGS_MAX_CONCURRENT_STREAMS = 100 (reasonable default, valid range: 0-2^32-1)
        b'\x00\x05\x00\x01\x00\x00'  # SETTINGS_MAX_FRAME_SIZE = 16384 (default, valid range: 2^14-2^24-1)
        b'\x00\x06\x00\x00\xFF\xFF'  # SETTINGS_MAX_HEADER_LIST_SIZE = 65535 (reasonable default, valid range: 0-2^32-1)
    )
    return length + frame_type + flags + stream_id + payload

 

class Request:
    @classmethod
    def parse_request(cls, raw_request):
     
        try:
            lines = raw_request.split("\r\n")
            if not lines or len(lines[0].strip()) == 0:
                raise ValueError("Request line is empty or malformed.")

            # Parse the request line
            request_line = lines[0].strip().split()
            if len(request_line) != 3:
                raise ValueError(f"Malformed request line: {lines[0]}")

            method, path, http_version = request_line
            headers = {}
            body = ""

            # Parse headers
            for line in lines[1:]:
                if line == "":  # Empty line indicates start of the body
                    body_index = lines.index(line) + 1
                    body = "\r\n".join(lines[body_index:])
                    break
                if ": " in line:  # Ensure it's a valid header format
                    header_key, header_value = line.split(": ", 1)
                    headers[header_key] = header_value

            return cls(method, path, http_version, headers, body)
        except Exception as e:
            print(f"Error parsing request: {e}")
            return None

    def __init__(self, method, path, http_version, headers=None, body=""):
        self.method = method
        self.path = path
        self.http_version = http_version
        self.headers = headers or {}
        self.raw_body = body  # Store the raw body
        self.parsed_body = self._parse_body()  # Parse the body

    def _parse_body(self):
        """Parses the body if it is in URL-encoded format (e.g., username=kiwi&password=123)."""
        content_type = self.headers.get("Content-Type", "")
        if content_type == "application/x-www-form-urlencoded":
            # Parse the URL-encoded body into a dictionary
            return {key: value[0] if len(value) == 1 else value for key, value in parse_qs(self.raw_body).items()}
        return {}

    def get_param(self, key):
        """Get a parameter from the parsed body."""
        return self.parsed_body.get(key)

    def __getattr__(self, key):
        """Allow access to parsed body variables as attributes."""
        if key in self.parsed_body:
            return self.parsed_body[key]
        raise AttributeError(f"'Request' object has no attribute '{key}'")

    def add_header(self, key, value):
        """Add a new header or update an existing header."""
        self.headers[key] = value

    def get_header(self, key):
        """Get the value of a header."""
        return self.headers.get(key)

    def remove_header(self, key):
        """Remove a header."""
        if key in self.headers:
            del self.headers[key]

    def __str__(self):
        """Return a string representation of the request with line spaces after each field and headers on separate lines."""
        headers_str = '\n'.join([f"{key}: {value}" for key, value in self.headers.items()])
        return (f"Method: {self.method}\n"
                f"Path: {self.path}\n"
                f"HTTP Version: {self.http_version}\n"
                f"Headers:\n{headers_str}\n"
                f"Body: {self.raw_body}\n"
                f"Parsed Body: {self.parsed_body}\n")

def is_binary(data):
    try:
        data.decode('utf-8')
        if any(b < 32 or b > 127 for b in data):
            return True  # It's likely binary if non-printable characters are found
        return False  # It's text if all characters are printable
     
    except UnicodeDecodeError:
        return True  # It's binary
    



# def receive_request(client_socket):
#     try:
#         # Initialize the HTTP/2 request handler
#         http2_request = Http2Request()
#         request_data = client_socket.recv(1024)
#         print('\n')
#         print("Received raw data from client:")
#         print(request_data)
#         print('\n')

#         if is_binary(request_data):
#             print('Binary data detected, parsing HTTP/2 request')
#             if b"PRI * HTTP/2.0" in request_data:
#                 print("HTTP/2 connection preface received")
#                 print('\n')
#                 settings_frame = create_settings_frame()
#                 client_socket.sendall(settings_frame)
#                 print("Server sent SETTINGS frame")
#                 return 'preface', True
#             else:
#                 print("Processing HTTP/2 frame")
#                 processed_frame = http2_request.process_frame(request_data) # dict returned
#                 return processed_frame, True

#         # If it's not binary, handle HTTP/1.1 request
#         else:
#             print('Textual data detected, parsing HTTP/1.1 request')
#             request_obj = Request.parse_request(request_data.decode('utf-8'))
#             return request_obj, False

#     except Exception as e:
#         print(f"Error receiving request: {e}")
#         return None


def send_response(status_code, headers=None, body="", timeout=3600):
    status_messages = {
        200: "OK",
        404: "Not Found",
        500: "Internal Server Error",
        400: "Bad Request",
        405: "Method Not Allowed",
        101: "Switching Protocols",
        401: "Unauthorized",
        304: "Not Modified",  
    }
    status_message = status_messages.get(status_code, "Unknown")
    response_line = f"HTTP/1.1 {status_code} {status_message}"
    headers = headers or {}

    if isinstance(body, bytes):  # Binary content (e.g., images)
        headers["Content-Type"] = "application/octet-stream"
        headers["Content-Length"] = len(body)
    else:  # Text content (e.g., HTML)
        headers["Content-Length"] = len(body.encode('utf-8'))

    headers_str = '\r\n'.join([f"{key}: {value}" for key, value in headers.items()])
    response = f"{response_line}\r\n{headers_str}\r\n\r\n{body}"

    return response.encode('utf-8')

# def send_response_http2(status, headers, body, stream_id):
#     disallowed_headers = {'connection', 'keep-alive'}  # Lowercase all entries
#     filtered_headers = {k: v for k, v in headers.items() if k.lower() not in disallowed_headers}

#     headers_list = [(key, value) for key, value in filtered_headers.items()]
#     pseudo_headers = [(':status', str(status))]
#     kiwi_headers = pseudo_headers + headers_list
#     final_headers = [(key.lower(), value.lower()) for key, value in kiwi_headers]

#     # Use HPACK encoder to encode headers
#     encoder = Encoder()
#     encoded_headers = encoder.encode(final_headers)

#     headers_frame = (
#         len(encoded_headers).to_bytes(3, byteorder='big')  # Length of encoded headers
#         + b'\x01'  # Type: HEADERS
#         + b'\x04'  # Flags: END_HEADERS
#         + stream_id.to_bytes(4, byteorder='big', signed=False)  # Stream ID
#         + encoded_headers
#     )

#     # Check if body is a string and convert to bytes if necessary
#     if isinstance(body, str):
#         body = body.encode('utf-8')  # Convert string to bytes (UTF-8 encoding)

#     # Max HTTP/2 frame size
#     max_frame_size = 16384

#     # Send the data in chunks if the body is too large
#     data_frames = []
#     offset = 0
#     body_length = len(body)

#     while offset < body_length:
#         chunk = body[offset:offset + max_frame_size]
#         data_frame = (
#             len(chunk).to_bytes(3, byteorder='big')  # Length of payload
#             + b'\x00'  # Type: DATA
#             + (b'\x01' if offset + max_frame_size >= body_length else b'\x00')  # Flags: END_STREAM if it's the last chunk
#             + stream_id.to_bytes(4, byteorder='big', signed=False)  # Stream ID
#             + chunk
#         )
#         data_frames.append(data_frame)
#         offset += max_frame_size

#     # Combine headers frame with all data frames
#     return headers_frame + b''.join(data_frames)



class Http2Request:
    def __init__(self, client_socket):
        self.streams = {}  
        self.connection_window_size = 65535 
        self.client_socket = client_socket 

    def parse_frame(self, frame_data):
        """Parses a single HTTP/2 frame."""
        if len(frame_data) < 9:
            raise ValueError("Frame is too short")

        length = int.from_bytes(frame_data[:3], 'big')
        frame_type = frame_data[3]
        flags = frame_data[4]
        stream_id = int.from_bytes(frame_data[5:9], 'big') & 0x7FFFFFFF

        if len(frame_data) < 9 + length:
            raise ValueError("Frame data is smaller than specified length")

        payload = frame_data[9:9 + length]
        return length, frame_type, flags, stream_id, payload
    
    def send_window_update(self, stream_id, window_size_increment):
        """Sends a WINDOW_UPDATE frame to the client."""
        window_update_frame = (
            (4).to_bytes(3, byteorder='big')  # Length of the payload (4 bytes for window size increment)
            + b'\x08'  # Frame type (WINDOW_UPDATE)
            + b'\x00'  # Flags (none for WINDOW_UPDATE)
            + stream_id.to_bytes(4, byteorder='big', signed=False)
            + window_size_increment.to_bytes(4, byteorder='big', signed=False)
        )
        print(f"Sending WINDOW_UPDATE: stream_id={stream_id}, increment={window_size_increment}")
        return window_update_frame
    
    def send_push_promise(self, parent_stream_id, promised_stream_id, headers):
    
        encoder = Encoder()
        encoded_headers = encoder.encode(headers)

        push_promise_frame = (
            len(encoded_headers + b'\x04').to_bytes(3, byteorder='big')  # Payload length
            + b'\x05'  # Frame type (PUSH_PROMISE)
            + b'\x00'  # Flags
            + parent_stream_id.to_bytes(4, byteorder='big', signed=False)
            + promised_stream_id.to_bytes(4, byteorder='big', signed=False)
            + encoded_headers
        )

        print(f"Sending PUSH_PROMISE: parent_stream_id={parent_stream_id}, promised_stream_id={promised_stream_id}, headers={headers}")
        self.client_socket.sendall(push_promise_frame)
        return promised_stream_id

    def send_pushed_resource(self, status, headers, body, stream_id):
        
        return self.send_response_http2(status, headers, body, stream_id)



    def process_frame(self, frame):
        length, frame_type, flags, stream_id, payload = self.parse_frame(frame)
        print(f"Parsed frame: length={length}, type={frame_type}, flags={flags}, stream_id={stream_id}, payload={payload}")

        if stream_id not in self.streams:
            self.streams[stream_id] = {"headers": {}, "body": "", "window_size": 65535}

        if frame_type == 0x0:  # DATA frame
            data_length = len(payload)
            if data_length > self.streams[stream_id]["window_size"]:
                raise ValueError("Received data exceeds stream-level window size")
            if data_length > self.connection_window_size:
                raise ValueError("Received data exceeds connection-level window size")

            # Decrease window sizes
            self.streams[stream_id]["window_size"] -= data_length
            self.connection_window_size -= data_length

            # Process the data
            self.streams[stream_id]["body"] += payload.decode(errors='ignore')
            end_stream = flags & 0x1 != 0

            # Send a WINDOW_UPDATE frame to acknowledge received data
            window_update_frame = self.send_window_update(stream_id, data_length)
            self.client_socket.sendall(window_update_frame)

            return {"frame_type": "DATA", "stream_id": stream_id, "data": self.streams[stream_id]["body"], "end_stream": end_stream}

        elif frame_type == 0x1:  # HEADERS frame
            has_priority = flags & 0x20 != 0
            priority_offset = 5 if has_priority else 0
            encoded_headers_start = 9 + priority_offset
            encoded_headers = frame[encoded_headers_start:9 + length]

            try:
                decoder = Decoder()
                decoded_headers = decoder.decode(encoded_headers)
                print('\n')
                print('headers after decoding')
                print(decoded_headers)
            except Exception as e:
                print("Error decoding headers:", e)
                decoded_headers = {}

            self.streams[stream_id]["headers"] = decoded_headers
            end_stream = flags & 0x1 != 0
            return {"frame_type": "HEADERS", "stream_id": stream_id, "headers": decoded_headers, "end_stream": end_stream}

        elif frame_type == 0x2:  # PRIORITY frame
            if len(payload) < 5:
                raise ValueError("PRIORITY frame payload too short")

            stream_dependency = int.from_bytes(payload[:4], 'big') & 0x7FFFFFFF
            weight = payload[4] + 1

            return {"frame_type": "PRIORITY", "stream_id": stream_id, "dependency": stream_dependency, "weight": weight}

        elif frame_type == 0x3:  # RST_STREAM frame
            if len(payload) != 4:
                raise ValueError("RST_STREAM frame payload must be 4 bytes")

            error_code = int.from_bytes(payload, 'big')
            del self.streams[stream_id]

            return {"frame_type": "RST_STREAM", "stream_id": stream_id, "error_code": error_code}

        elif frame_type == 0x4:  # SETTINGS frame
            settings = {}
            for i in range(0, len(payload), 6):
                setting_id = int.from_bytes(payload[i:i+2], 'big')
                setting_value = int.from_bytes(payload[i+2:i+6], 'big')
                settings[setting_id] = setting_value

            # Send ACK if required
            if flags & 0x1 == 0:
                ack_frame = b'\x00\x00\x00\x04\x01\x00\x00\x00\x00'
                self.client_socket.sendall(ack_frame)

            return {"frame_type": "SETTINGS", "settings": settings}

        elif frame_type == 0x5:  # PUSH_PROMISE frame
            promised_stream_id = int.from_bytes(payload[:4], 'big') & 0x7FFFFFFF
            encoded_headers = payload[4:]

            try:
                decoder = Decoder()
                decoded_headers = decoder.decode(encoded_headers)
            except Exception as e:
                print("Error decoding push promise headers:", e)
                decoded_headers = {}

            return {"frame_type": "PUSH_PROMISE", "stream_id": stream_id, "promised_stream_id": promised_stream_id, "headers": decoded_headers}

        elif frame_type == 0x6:  # PING frame
            if len(payload) != 8:
                raise ValueError("PING frame payload must be 8 bytes")

            # Echo the PING frame with the ACK flag set
            ping_response = b'\x00\x00\x08\x06\x01\x00\x00\x00\x00' + payload
            self.client_socket.sendall(ping_response)

            return {"frame_type": "PING", "payload": payload}

        elif frame_type == 0x7:  # GOAWAY frame
            if len(payload) < 8:
                raise ValueError("GOAWAY frame payload too short")

            last_stream_id = int.from_bytes(payload[:4], 'big') & 0x7FFFFFFF
            error_code = int.from_bytes(payload[4:8], 'big')
            additional_debug_data = payload[8:].decode(errors='ignore')

            return {"frame_type": "GOAWAY", "last_stream_id": last_stream_id, "error_code": error_code, "debug_data": additional_debug_data}

        elif frame_type == 0x8:  # WINDOW_UPDATE frame
            if len(payload) != 4:
                raise ValueError("WINDOW_UPDATE frame payload must be 4 bytes")

            window_size_increment = int.from_bytes(payload, byteorder='big')
            if stream_id == 0:  # Connection-level window update
                self.connection_window_size += window_size_increment
                print(f"Updated connection-level window size: {self.connection_window_size}")
            else:  # Stream-level window update
                if stream_id not in self.streams:
                    self.streams[stream_id] = {"headers": {}, "body": "", "window_size": 65535}
                self.streams[stream_id]["window_size"] += window_size_increment
                print(f"Updated stream-level window size: stream_id={stream_id}, new_window_size={self.streams[stream_id]['window_size']}")

            return {"frame_type": "WINDOW_UPDATE", "stream_id": stream_id, "increment": window_size_increment}


        else:
            print(f"Unhandled frame type: {frame_type}")
            return {"frame_type": "UNKNOWN"}

    def receive_request(self):
        try:
            request_data = self.client_socket.recv(1024)
            if request_data==b'':
                return None
                            
            print('\n')
            print("Received raw data from client:")

            print(request_data)
            print('\n')

            if is_binary(request_data):
                print('Binary data detected, parsing HTTP/2 request')
                if b"PRI * HTTP/2.0" in request_data:
                    print("HTTP/2 connection preface received")
                    print('\n')
                    settings_frame = create_settings_frame()
                    self.client_socket.sendall(settings_frame)
                    print("Server sent SETTINGS frame")
                    return 'preface', True
                else:
                    print("Processing HTTP/2 frame")
                    processed_frame = self.process_frame(request_data)  # dict returned
                    return processed_frame, True

            # If it's not binary, handle HTTP/1.1 request
            else:
                # print(request_data)
                # print('Textual data detected, parsing HTTP/1.1 request')
                # request_obj = Request.parse_request(request_data.decode('utf-8'))
                return None

        except Exception as e:
            print(f"Error receiving request: {e}")
            return None

    def send_response_http2(self, status, headers, body, stream_id):
        disallowed_headers = {'connection', 'keep-alive'}
        filtered_headers = {k: v for k, v in headers.items() if k.lower() not in disallowed_headers}

        headers_list = [(key, value) for key, value in filtered_headers.items()]
        pseudo_headers = [(':status', str(status))]
        kiwi_headers = pseudo_headers + headers_list
        final_headers = [(key.lower(), value.lower()) for key, value in kiwi_headers]

        encoder = Encoder()
        encoded_headers = encoder.encode(final_headers)

        headers_frame = (
            len(encoded_headers).to_bytes(3, byteorder='big')
            + b'\x01'
            + b'\x04'
            + stream_id.to_bytes(4, byteorder='big', signed=False)
            + encoded_headers
        )

        if isinstance(body, str):
            body = body.encode('utf-8')

        max_frame_size = 16384
        data_frames = []
        offset = 0
        body_length = len(body)

        while offset < body_length:
            chunk_size = min(max_frame_size, body_length - offset)
            
            # Ensure we respect the window sizes
            while chunk_size > min(self.connection_window_size, self.streams[stream_id]["window_size"]):
                pass  # Wait until a WINDOW_UPDATE frame increases the size
            
            chunk = body[offset:offset + chunk_size]
            data_frame = (
                len(chunk).to_bytes(3, byteorder='big')
                + b'\x00'
                + (b'\x01' if offset + chunk_size >= body_length else b'\x00')
                + stream_id.to_bytes(4, byteorder='big', signed=False)
                + chunk
            )
            data_frames.append(data_frame)
            offset += chunk_size

            # Update the window sizes
            self.connection_window_size -= chunk_size
            self.streams[stream_id]["window_size"] -= chunk_size

            print(f"Sent DATA frame: stream_id={stream_id}, chunk_size={chunk_size}, "
              f"remaining_connection_window={self.connection_window_size}, "
              f"remaining_stream_window={self.streams[stream_id]['window_size']}")
        return headers_frame + b''.join(data_frames)

