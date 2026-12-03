CREATE DATABASE IF NOT EXISTS student_management;
USE student_management;

CREATE TABLE IF NOT EXISTS students (
    id INT AUTO_INCREMENT PRIMARY KEY,
    usn VARCHAR(20) NOT NULL UNIQUE,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(120) NOT NULL UNIQUE,
    phone VARCHAR(15) NOT NULL,
    guardian_phone VARCHAR(15) NOT NULL DEFAULT '',
    department VARCHAR(20) NOT NULL,
    semester TINYINT NOT NULL,
    cgpa DECIMAL(4, 2) NOT NULL,
    attendance DECIMAL(5, 2) NOT NULL DEFAULT 85.00,
    photo_filename VARCHAR(255) NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

INSERT IGNORE INTO students (usn, full_name, email, phone, guardian_phone, department, semester, cgpa, attendance)
VALUES
    ('1MS22CS001', 'Aarav Sharma', 'aarav.sharma@college.edu', '9876543210', '9876500001', 'CSE', 6, 9.15, 94.50),
    ('1MS22IS014', 'Priya Nair', 'priya.nair@college.edu', '9845012345', '9845000002', 'ISE', 6, 8.84, 88.00),
    ('1MS22EC027', 'Rohan Kulkarni', 'rohan.kulkarni@college.edu', '9900112233', '9900100003', 'ECE', 4, 8.20, 79.50),
    ('1MS23AI009', 'Sneha Patel', 'sneha.patel@college.edu', '9731098765', '9731000004', 'AI&ML', 4, 9.42, 96.00),
    ('1MS21ME033', 'Vikram Verma', 'vikram.verma@college.edu', '9611223344', '9611200005', 'ME', 8, 7.95, 68.00);

CREATE TABLE IF NOT EXISTS attendance_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    attendance_date DATE NOT NULL,
    status VARCHAR(10) NOT NULL,
    marked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uniq_student_date (student_id, attendance_date),
    CONSTRAINT fk_attendance_student
        FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS notification_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    guardian_phone VARCHAR(20) NOT NULL,
    attendance_date DATE NOT NULL,
    message TEXT NOT NULL,
    provider VARCHAR(30) NOT NULL DEFAULT 'simulated',
    status VARCHAR(20) NOT NULL DEFAULT 'Sent',
    error_detail TEXT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_notification_student
        FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS app_settings (
    setting_key VARCHAR(50) PRIMARY KEY,
    setting_value VARCHAR(255) NOT NULL DEFAULT '',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
