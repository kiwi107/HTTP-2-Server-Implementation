import os
import socket
import threading
import http_pack as http
import ssl
import pandas as pd
import time
import hashlib
from urllib.parse import parse_qs
import json

#  Initialize the server
def initialize_server(port):
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.bind(('', port))
    server_socket.listen(5)  # Allows up to 5 queued connections
    print(f'Server is ready to receive on port {port}')
    print(f'Access the server at: https://localhost:{port}')
    # Wrap the server socket with SSL
    context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
    context.load_cert_chain(certfile="server.crt", keyfile="server.key")

    context.set_alpn_protocols(["h2", "http/1.1"])  # Add support for HTTP/2 and HTTP/1.1
    secure_socket = context.wrap_socket(server_socket, server_side=True)
    return secure_socket

# def initialize_server(port):
#     server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
#     server_socket.bind(('', port))
#     server_socket.listen(5)  # Allows up to 5 queued connections
#     print(f'Server is ready to receive on port {port}')
#     print(f'Access the server at: http://localhost:{port}')
#     return server_socket

    
# Send HTTP/2 connection preface
def send_http2_preface(connection_socket):
    """Send HTTP/2 connection preface to the client."""
    connection_preface = b"PRI * HTTP/2.0\r\n\r\nSM\r\n\r\n"
    connection_socket.send(connection_preface)
    print("Sent HTTP/2 connection preface.")

    # Send SETTINGS frame (empty for now, can be expanded as per your requirement)
    settings_frame = b"\x00\x00\x00\x00"  # Simplified empty SETTINGS frame
    connection_socket.send(settings_frame)
    print("Sent HTTP/2 SETTINGS frame.")




def get_file_etag(file_path):
    """Generate a unique ETag based on file content."""
    hash_md5 = hashlib.md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_md5.update(chunk)
    return f'"{hash_md5.hexdigest()}"'

def get_file_last_modified(file_path):
    """Get the last modified time of the file."""
    timestamp = os.path.getmtime(file_path)
    return time.gmtime(timestamp)

def serve_static_file(file_path, request):
    """Serve a static file (HTML, images, etc.) with cache control headers."""
    if not os.path.isfile(file_path):
        status = 404
        body = "<h1>404 Not Found</h1>"
        content_type = "text/html"
    else:
        status = 200
        etag = get_file_etag(file_path)
        last_modified = get_file_last_modified(file_path)

        if 'If-None-Match' in request['headers'] and request['headers']['If-None-Match'] == etag:
            status = 304
            body = ""  # No content if not modified
            content_type = "text/html"
        elif 'If-Modified-Since' in request['headers']:
            request_time = time.mktime(time.strptime(request['headers']['If-Modified-Since'], '%a, %d %b %Y %H:%M:%S GMT'))
            if request_time >= time.mktime(last_modified):
                status = 304
                body = ""  # No content if not modified
                content_type = "text/html"
            else:
                # Read file as binary
                with open(file_path, 'rb') as file:
                    content = file.read()
                    body = content
                    content_type = determine_content_type(file_path)
        else:
            with open(file_path, 'rb') as file:
                content = file.read()
                body = content
                content_type = determine_content_type(file_path)
          

        headers = {
            "ETag": etag,
            "Last-Modified": time.strftime('%a, %d %b %Y %H:%M:%S GMT', last_modified),
            "Cache-Control": "public, max-age=3600",  # Cache for 1 hour
        }

    return status, body, content_type, headers

def determine_content_type(file_path):
    """Determine the content type based on file extension."""
    if file_path.endswith(".html"):
        return "text/html"
    elif file_path.endswith(".css"):
        return "text/css"
    elif file_path.endswith(".js"):
        return "application/javascript"
    elif file_path.endswith(".png"):
        return "image/png"
    elif file_path.endswith(".jpg"):
        return "image/jpg"
    elif file_path.endswith(".gif"):
        return "image/gif"
    elif file_path.endswith(".pdf"):
        return "application/pdf"
    else:
        return "application/octet-stream"
    


def transform_headers(headers_array):
    # Normalize keys to standard header format (capitalize each word)
    headers_dict = {key.lstrip(':').replace('-', ' ').title().replace(' ', '-'): value 
                    for key, value in headers_array}
    return headers_dict




def authenticate_user(cookie):
    if not cookie:
        # If cookie is missing, return an unauthenticated response
        return None, 401, "Unauthorized: No Cookie Provided"

    try:
        user_id = cookie.split('=')[1]  # Extract the user ID from the cookie
    except IndexError:
        return None, 500, "Invalid cookie format"

    # Read the user data from users.csv into a DataFrame
    df = pd.read_csv("./data/users.csv", delimiter="\t")
    user_info = df[df["id"] == user_id]

    if not user_info.empty:
        return user_info.iloc[0].to_dict(), 200, "Authenticated"
    else:
        return None, 404, "User not found"






def handle_login_form(request, http2_agent):
    # Read the CSV fil
    df = pd.read_csv("./data/users.csv", delimiter=",")
    
    # Parse the query string to extract username and password
    params = parse_qs(request['data'])
    input_username = params.get('username', [None])[0]
    input_password = params.get('password', [None])[0]

    # Check if username exists in the CSV file
    user_data = df[df['username'] == input_username]
    
    if not user_data.empty:
        stored_password = user_data.iloc[0]['password']
        if str(input_password) == str(stored_password):
            user_id = user_data.iloc[0]["id"]
            headers = {
                "Set-Cookie": f"id={user_id}; Path=/", 

            }
           
            body = """
            <html>
                <head><title>Login Successful</title></head>
                <body>
                    <h1>Login Successful!</h1>
                    <p>Your login was successful.</p>
                    <a href="/">Click here to return to the homepage.</a>
                </body>
            </html>
            """
            return http2_agent.send_response_http2(200, headers=headers, body=body, stream_id=request['stream_id'])
            
        else:
            print("Incorrect password.")
    else:
         print('no username found')


    





# Function to get the profile page
def get_profile(request):
    headers = request['headers']
    cookie_header = dict(headers).get('cookie', '')

    if cookie_header:
        cookie_header = cookie_header.split('=', 1)[1]
        # Load user data from CSV
        df = pd.read_csv("./data/users.csv", delimiter=",")
        
        # Find user data matching the cookie ID
        user_data = df[df['id'] == cookie_header].iloc[0]  # Get the first match, assuming 'id' is unique

        # Prepare the profile body
        body = "<span>Navbar</span><a href='/'>Home</a><a href='/profile'>Profile</a><a href='/pages/login.html'>Login</a><hr>"
        body += "<h1>User Profile</h1>"
        body += "<ul>"
        for key, value in user_data.items():
            body += f"<li><strong>{key}:</strong> {value}</li>"
        body += "</ul>"

        # Form to update the user's name
        body += "<hr>"
        body += "<h2>Update Name</h2>"
        body += "<label for='new_name'>New Name:</label>"
        body += "<input type='text' id='new_name' name='new_name' required>"
        body += "<button onclick='updateName()'>Update Name</button>"

        # Form to delete the account
        body += "<hr>"
        body += "<h2>Delete Account</h2>"
        body += "<button onclick='deleteAccount()'>Delete Account</button>"

        # Add JavaScript for fetch-based requests
        body += "<script>"
        body += "function updateName() {"
        body += "  const newName = document.getElementById('new_name').value;"
        body += "  fetch('/update_name', {"
        body += "    method: 'PUT',"
        body += "    headers: { 'Content-Type': 'application/json' },"
        body += "    body: JSON.stringify({ username: newName })"
        body += "  }).then(response => response.text())"
        body += "    .then(data => {"
        body += "      document.body.innerHTML = data;"  # Replace the entire body content with the server response
        body += "    })"
        body += "    .catch(error => {"
        body += "      document.body.innerHTML = '<p>Error updating name: ' + error + '</p>';"  # Display error message
        body += "    });"
        body += "} "
        body += "function deleteAccount() {"
        body += "  if (confirm('Are you sure you want to delete your account?')) {"
        body += "    fetch('/delete_account', {"
        body += "      method: 'DELETE'"
        body += "    }).then(response => response.text())"
        body += "      .then(data => {"
        body += "        document.body.innerHTML = data;"  # Replace the entire body content with the server response
        body += "      })"
        body += "      .catch(error => {"
        body += "        document.body.innerHTML = '<p>Error deleting account: ' + error + '</p>';"  # Display error message
        body += "      });"
        body += "  }"
        body += "} "
        body += "</script>"

        headers = {
            # Any other headers you want to include
        }

        return 200, body, "text/html", headers

    else:
        print('here')
        # If no cookie, user is not authenticated
        body = "<span>Navbar</span><a href='/'>Home</a><a href='/profile'>Profile</a><a href='/pages/login.html'>Login</a><hr>"
        body += "<h1>Authentication Required</h1>"
        body += "<p>You are not authenticated. Please log in to view your profile.</p>"
        headers = {
            # Any other headers you want to include
        }

        return 401, body, "text/html", headers


# Function to delete a user
def delete_user(request, http2_agent):  
    headers = request['headers']
    cookie_header = dict(headers).get('cookie', '').split('=', 1)[1]


    # Load the users DataFrame
    df = pd.read_csv("./data/users.csv", delimiter=",")

    # Remove the user with the given ID
    df = df[df['id'] != cookie_header]

    # Save the updated DataFrame back to the CSV file
    df.to_csv("./data/users.csv", index=False)

    # Prepare the HTML response
    body = """
    <html>
        <head><title>Account Deleted</title></head>
        <body>
            <h1>Account Deleted</h1>
            <p>Your account has been successfully deleted.</p>
            <a href="/">Click here to return to the homepage.</a>
        </body>
    </html>
    """
    headers = {
            'Set-Cookie': 'id=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/'
        }
    return http2_agent.send_response_http2(200, headers=headers, body=body, stream_id=request['stream_id'])

# Function to update a user's username
def update_username(request, data_request, http2_agent):
   
    headers = request['headers']
    cookie_header = dict(headers).get('cookie', '').split('=', 1)[1]

    data = json.loads(data_request['data'])  
    input_username = data.get('username', None)
 

    if not input_username:
        body = """
        <html>
            <head><title>Update Failed</title></head>
            <body>
                <h1>Update Failed</h1>
                <p>Invalid username. Please try again.</p>
                <a href="/profile">Click here to return to your profile.</a>
            </body>
        </html>
        """
        return http2_agent.send_response_http2(400, headers=headers, body=body, stream_id=request['stream_id'])

    # Load the users DataFrame
    df = pd.read_csv("./data/users.csv", delimiter=",")

    # Update the username for the given ID
    df.loc[df['id'] == cookie_header, 'username'] = input_username

    # Save the updated DataFrame back to the CSV file
    df.to_csv("./data/users.csv", index=False)

    # Prepare the HTML response
    body = """
    <html>
        <head><title>Username Updated</title></head>
        <body>
            <h1>Username Updated</h1>
            <p>Your username has been successfully updated.</p>
            <a href="/profile">Click here to return to your profile.</a>
        </body>
    </html>
    """
    headers={}
    return http2_agent.send_response_http2(200, headers=headers, body=body, stream_id=request['stream_id'])

def serve_css_file(file_path):
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        return 200, content, "text/css", {}
    except FileNotFoundError:
        return 404, "/* 404 Not Found */", "text/css", {}
    except Exception as e:
        print(f"Error serving CSS file: {e}")
        return 500, "/* Internal Server Error */", "text/css", {}

def handle_routes(request, connection_socket, http2, http2_agent):
    if http2 == False:
        method = request.method
        path = request.path
        body = request.parsed_body
        new_request = request
    else:  # HTTP/2 handling
        if request['frame_type'] == 'HEADERS':
            method = next((value for key, value in request['headers'] if key == ':method'), None)
            path = next((value for key, value in request['headers'] if key == ':path'), None)
            stream_id = request['stream_id']
            headers = transform_headers(request['headers'])

            new_request = {
                'method': method,
                'path': path,
                'headers': headers
            }

            if method == "GET":
                if path == "/":
                    # Serve the index.html file
                    status, content, content_type, headers = serve_static_file("pages/index.html", new_request)
                   
                elif path == "/index.html":
                    status, content, content_type, headers = serve_static_file("pages/index.html", new_request)
                elif path.startswith("/images/"):
                    status, content, content_type, headers = serve_static_file("." + path, new_request)  # Serve images
                elif path == "/pages/login.html":
                    status, content, content_type, headers = serve_static_file("pages/login.html", new_request)
                elif path == '/profile':
                    status, content, content_type, headers = get_profile(request)
                else:
                    status, content, content_type, headers = 404, "<h1>404 Not Found</h1>", "text/html", {}
                
                headers.update({
                    "Content-Type": content_type,
                    "Connection": "keep-alive",
                    "Keep-Alive": "timeout=3000"
                })

                if http2 == False:
                    response = http.send_response(status, headers=headers, body=content)
                else:
                    response = http2_agent.send_response_http2(status, headers=headers, body=content, stream_id=stream_id)

                return response

            elif method == "POST":
                request, http2 = http2_agent.receive_request()
                if path == "/login":
                    response = handle_login_form(request, http2_agent)
                    return response
            elif method == "PUT":
                request_data, http2 = http2_agent.receive_request()
                if path == "/update_name":
                    response = update_username(request, request_data, http2_agent)
                    return response

            elif method == "DELETE":
                if path == "/delete_account":
                    response = delete_user(request, http2_agent)
                    return response

            else:
                return None  # Method not allowed or other error

        elif request['frame_type'] == 'SETTINGS':
            print('SETTINGS frame received')
            print('Client acknowledged settings')
            return None


def handle_browser_request(connection_socket):
    http2_agent = http.Http2Request(client_socket=connection_socket)
    try:
        while True:
            request, http2 = http2_agent.receive_request()
            if request == b'':
                continue
            if request == 'preface':
                # Continue waiting for the actual HTTP/2 frames after the preface
                continue

            response = handle_routes(request, connection_socket, http2, http2_agent)
            if response == None:
                continue

            connection_socket.sendall(response)
            headers = request['headers']  # Get the list of headers
            path = next((value for key, value in headers if key == ':path'), None)  # Find the :path value
            # if path=='/':
               

    except Exception as e:
        print(f"Error handling browser request: {e}")

# Main server function
def main_server():
    server_port = 12000
    server_socket = initialize_server(server_port)
    while True:
        try:
            connection_socket, addr = server_socket.accept()
            print('\n')
            # print(f'TCP Connection established with {addr}'
            print('\n')
            thread = threading.Thread(target=handle_browser_request, args=(connection_socket,))
            thread.start()
        except ssl.SSLError as ssl_error:
            # Handle SSL handshake errors
            print(f"SSL Error: {ssl_error}")
            continue  
        except Exception as e:
         
            print(f"Error accepting connection: {e}")
            continue  

if __name__ == "__main__":
    main_server()