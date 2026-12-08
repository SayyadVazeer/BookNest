CREATE DATABASE IF NOT EXISTS digital_library;
USE digital_library;

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(80) NOT NULL,
    email VARCHAR(120) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS books (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(150) NOT NULL,
    author VARCHAR(120) NOT NULL,
    category VARCHAR(60) NOT NULL,
    description VARCHAR(300) NOT NULL,
    total_copies INT NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS borrow_records (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    book_id INT NOT NULL,
    borrowed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    returned_at TIMESTAMP NULL DEFAULT NULL,
    CONSTRAINT fk_borrow_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT fk_borrow_book FOREIGN KEY (book_id) REFERENCES books (id) ON DELETE CASCADE
);

INSERT INTO books (title, author, category, description, total_copies) VALUES
('The Pragmatic Programmer', 'Andrew Hunt and David Thomas', 'Software',
 'Timeless advice on craft, care and pragmatism in everyday software work.', 3),
('Clean Code', 'Robert C. Martin', 'Software',
 'How to write code that other humans can read, test and change safely.', 4),
('Designing Data-Intensive Applications', 'Martin Kleppmann', 'Software',
 'The ideas behind reliable, scalable and maintainable data systems.', 2),
('Docker Deep Dive', 'Nigel Poulton', 'DevOps',
 'A friendly tour of images, containers, registries and Compose.', 3),
('Kubernetes Up and Running', 'Kelsey Hightower', 'DevOps',
 'Practical patterns for running containers in production clusters.', 2),
('The Phoenix Project', 'Gene Kim', 'DevOps',
 'A novel about flow, feedback and shipping software without the chaos.', 2),
('Site Reliability Engineering', 'Niall Richard Murphy', 'DevOps',
 'How Google builds and runs reliable systems at scale.', 1),
('Deep Work', 'Cal Newport', 'Productivity',
 'Focused work is a skill worth building in a distracted world.', 3),
('Atomic Habits', 'James Clear', 'Productivity',
 'Small, repeatable behaviors that compound into real change.', 4),
('Sapiens', 'Yuval Noah Harari', 'History',
 'A sweeping look at how humans came to shape the modern world.', 2),
('Thinking, Fast and Slow', 'Daniel Kahneman', 'Psychology',
 'Two modes of thought and the biases that come with them.', 2),
('The Midnight Library', 'Matt Haig', 'Fiction',
 'A quiet, hopeful story about the lives we could have lived.', 1);
