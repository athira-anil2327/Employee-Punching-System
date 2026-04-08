

# Employee Punching System

## Overview

This is a lightweight web-based Employee Punching System built using Flask. It allows employees to mark attendance through a simple interface while providing an admin panel to view and manage records.

The system focuses on simplicity and ease of use, making it suitable for small-scale applications or academic projects.



## Features

* **Punch In / Punch Out**

  * Employees can record their entry and exit times
  * Timestamp is captured in real-time via the backend

* **Admin Login**

  * Secure admin access through a dedicated login page
  * Prevents unauthorized viewing of attendance data

* **Admin Dashboard**

  * Displays all recorded attendance logs
  * Centralized monitoring of employee activity

* **Multiple Web Pages**

  * `index.html` – Main punching interface
  * `dashboard.html` – Employee view
  * `admin_login.html` – Admin authentication
  * `admin.html` – Admin panel


## Project Structure

```
Employee-Punching-System/
│── app.py                 # Flask backend logic
│── index.html             # Employee punch page
│── dashboard.html         # Employee dashboard
│── admin_login.html       # Admin login page
│── admin.html             # Admin dashboard
```


## Technologies Used

* **Backend:** Python (Flask)
* **Frontend:** HTML, CSS, JavaScript
* **Data Handling:** Basic file or in-memory storage (based on implementation in `app.py`)


## How It Works

1. The Flask server (`app.py`) handles all routing and logic.
2. Employees access the main page and submit punch requests.
3. The backend records timestamps when actions are triggered.
4. Admin logs in through `/admin_login`.
5. Attendance data is displayed in the admin panel (`admin.html`).



## Installation and Setup

1. Clone the repository:

   ```
   git clone https://github.com/your-username/employee-punching-system.git
   ```

2. Navigate to the project directory:

   ```
   cd employee-punching-system
   ```

3. Install Flask:

   ```
   pip install flask
   ```

4. Run the application:

   ```
   python app.py
   ```

5. Open in browser:

   ```
   http://127.0.0.1:5000/
   ```



## Limitations

* No advanced database integration
* Basic authentication (not production-level security)
* Limited scalability


## Future Improvements

* Add database support (SQLite/MySQL)
* Implement secure authentication (hashing, sessions)
* Add report generation and filtering
* Improve UI/UX and responsiveness

  
## License

This project is intended for educational and demonstration purposes.

