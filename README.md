# HTTP/2 Server Implementation

## Abstract

This project implements a basic HTTP/2 server in Python, supporting secure connections via SSL/TLS, user authentication, static file serving with caching, and dynamic content generation. The server handles HTTP/2 protocol features such as HPACK header compression, frame parsing, and multiplexing. It includes a simple web interface with login functionality, user profiles, and static asset serving.

## Features

- **HTTP/2 Protocol Support**: Full implementation of HTTP/2 including connection preface, SETTINGS frames, HEADERS, DATA, WINDOW_UPDATE, server push, and other frame types.
- **SSL/TLS Encryption**: Secure connections using SSL certificates for HTTPS.
- **HPACK Header Compression**: Custom implementation of HPACK encoding and decoding for efficient header transmission.
- **User Authentication**: Simple username/password authentication using CSV-based user storage.
- **Static File Serving**: Serves HTML, CSS, images, and other static files with proper content-type detection and caching headers (ETags, Last-Modified).
- **Dynamic Content**: Handles user profiles, login forms, and account management (update username, delete account).
- **Multithreading**: Concurrent handling of multiple client connections.
- **Web Interface**: Basic HTML pages for homepage, login, and user profiles with JavaScript for AJAX requests.

## File Descriptions

### Core Server Files

- **`server.py`**: The main server implementation. Initializes the SSL-wrapped socket server, handles client connections, and routes requests. Includes functions for:
  - Server initialization with HTTP/2 ALPN support
  - Static file serving with caching
  - User authentication and session management via cookies
  - Dynamic profile page generation
  - Account update and deletion operations
  - Request routing for GET, POST, PUT, DELETE methods

- **`http_pack.py`**: Handles HTTP/2 protocol specifics and HTTP/1.1 fallback. Contains:
  - `Request` class for parsing HTTP/1.1 requests
  - `Http2Request` class for HTTP/2 frame processing and response generation
  - Frame parsing and creation (HEADERS, DATA, SETTINGS, WINDOW_UPDATE, etc.)
  - HPACK integration for header encoding/decoding
  - Connection and stream-level flow control
  - Server push functionality for proactive resource delivery

- **`hpackdecoder.py`**: Custom HPACK (Header Compression for HTTP/2) implementation. Includes:
  - Huffman coding dictionary and decoding functions
  - Static header table as per RFC 7541
  - Dynamic table management for header compression
  - Integer and string encoding/decoding for HPACK

### Data and Static Assets

- **`data/users.csv`**: CSV file containing user data with columns: id, username, birthday, password. Used for authentication and profile display.

- **`pages/index.html`**: Homepage HTML with navigation links and an image display.

- **`pages/login.html`**: Login form with username and password fields.

- **`pages/style.css`**: Basic CSS styling for the web pages.

- **`images/snake.jpg`**: Sample image served by the server.

## Dependencies

The server requires the following Python packages (install via pip):

- `pandas`: For CSV data manipulation and user data handling
- `hpack`: For HPACK header compression (though a custom implementation is also included)
- `bitarray`: For bit-level operations in HPACK Huffman coding
- `urllib3`: For URL parsing utilities

## Installation and Setup

1. **Clone or download the project files** to your local machine.

2. **Install dependencies**:
   ```bash
   pip install pandas hpack bitarray urllib3
   ```

3. **SSL Certificates**: The server requires SSL certificates. You need to generate or provide:
   - `server.crt`: SSL certificate file
   - `server.key`: Private key file
   
   Place these files in the project root directory. You can generate self-signed certificates for testing:
   ```bash
   openssl req -x509 -newkey rsa:4096 -keyout server.key -out server.crt -days 365 -nodes
   ```

4. **User Data**: Ensure `data/users.csv` exists with user records. The format is:
   ```
   id,username,birthday,password
   ```



## Architecture

The server uses a multi-threaded architecture where each client connection spawns a new thread. The main components are:

1. **Connection Handling**: SSL socket accepts connections and negotiates HTTP/2 via ALPN
2. **Frame Processing**: Incoming HTTP/2 frames are parsed and processed by the `Http2Request` class
3. **Request Routing**: Based on method and path, requests are routed to appropriate handlers
4. **Response Generation**: Responses are encoded back into HTTP/2 frames with HPACK compression
5. **Flow Control**: Implements HTTP/2 flow control at connection and stream levels
6. **Server Push**: Supports proactive pushing of resources to clients


## Usage

1. **Start the server**:
   ```bash
   python server.py
   ```

2. **Access the server**: Open a web browser and navigate to `https://localhost:12000` (note: HTTPS is required for HTTP/2).

3. **Navigation**:
   - **/**: Homepage with navigation and image
   - **/pages/login.html**: Login page
   - **/profile**: User profile page (requires authentication)
   - **/images/**: Static images
   - **/pages/style.css**: CSS stylesheets

4. **API Endpoints**:
   - `POST /login`: Authenticate user with username/password
   - `GET /profile`: View user profile (authenticated users only)
   - `PUT /update_name`: Update username (authenticated users only)
   - `DELETE /delete_account`: Delete user account (authenticated users only)

