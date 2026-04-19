README 
WU Peihang 24108869D
COMP2322 assignment  

How to run this multi-thread web server?


Part 1: project structure:

You need to download the whole project folder:

project folder/
├── mtws.py              # server program 
├── README.md            # You are reading README itself
├── server.log           # track request-response status
│
├── www/                 # website root dictionary
│   ├── index.html       # main page file
│   ├── test.txt         # test text
│   └── testimage.jpg    # test image

www/index.html：

<!DOCTYPE html>
<html>
<head>
    <title>My Web Server</title>
</head>
<body>
    <h1>Welcome to My Web Server!</h1>
    <p>This server is working correctly!</p>
    <img src="testimage.jpg" alt="Test Image" width="300">
</body>
</html>

www/test.txt：

This is a test text file.
Hello from my custom web server!

www/testimage.jpg

Part2: commands to test the functionalities:


1.  Start the server: 
    Open a new cmd command window, cd[path],get into the project dictionary, start server by this command: 
   
    python mtws.py
   

2.  Test GET request:
    Open another command window, open project dictionary.
    
    curl http://127.0.0.1:8000/test.txt

    or browser: http://127.0.0.1:8000/test.txt

3.  Test GET HTML file:
    In this cmd command window,

    curl http://127.0.0.1:8000/index.html

    or browser: http://127.0.0.1:8000/index.html

4.  Test GET request: website mainpage root path(default index.html):
    
    curl http://127.0.0.1:8000/

    or browser: http://127.0.0.1:8000/

5.  Test GET testimage.jpg:
  
    http://127.0.0.1:8000/testimage.jpg

6.  Test GET HEAD request:
    
    curl -I http://127.0.0.1:8000/test.txt

7. Test 404 NOT Found:
   
   curl http://127.0.0.1:8000/nonexistent.html


8.  Test 403 Forbidden
   
    curl http://127.0.0.1:8000/../mtws.py


9.  Test 304 Not Modified（cache verification）:
    
    
    step 1: get the file's last-modified time by 

    curl -I http://127.0.0.1:8000/test.txt

    step 2: use the "Last-Modified" time to replace this command's time and send request:

    curl -H "If-Modified-Since: Mon, 1 Jan 2026 08:10:00 GMT" http://127.0.0.1:8000/test.txt -i



10. Test persistent connection（keep-alive）：
    
    
    curl -v http://127.0.0.1:8000/test.txt -H "Connection: keep-alive"


11. Test non-persistent connection(close)：
    

    curl -v http://127.0.0.1:8000/test.txt -H "Connection: close"



These are test commands for you to check all functionalities

After you finished testing, use "Ctrl+C" to close the server cmd window.

Part 3: you can check server.log to see all request-response status.

