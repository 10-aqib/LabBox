-- LabBox MySQL 8 Starter Worksheet
CREATE TABLE IF NOT EXISTS students (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    course VARCHAR(80) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO students (full_name, course)
VALUES ('LabBox Student', 'Virtual Systems and Services');

SELECT * FROM students;

