# Dynamic Portfolio Web Application

A fully-featured, dynamic portfolio web application built with **Flask**. This project includes secure form handling, image uploads, data validation, and admin management. Perfect for developers, freelancers, and professionals to showcase their work dynamically.

## ![Project Banner](https://github.com/rkstm7/images/blob/main/portfolio_dashboard1.png)

## ![Project Banner](https://github.com/rkstm7/images/blob/main/portfolio_dashboard2.png)

## ![Project Banner](https://github.com/rkstm7/images/blob/main/portfolio_dashboard3.png)

## ![Project Banner](https://github.com/rkstm7/images/blob/main/portfolio_dashboard4.png)

## Features

- **Dynamic Portfolio Sections**:

  - Home/About Me
  - Experience & Education
  - Skills & Services
  - Work/Projects
  - Achievements
  - Blog & Contact
  - Purpose & Album sections

- **Master Tables & CRUD Operations**:

  - Manage **roles, categories, skills, services**, and other master data.
  - Add, Edit, Delete entries dynamically.
  - Works for all main sections (Experience, Education, Work, Achievements, Blog, Albums, Services, Skills).

- **Admin Dashboard**:

  - Add, Edit, Delete roles, experiences, education, skills, services, projects, achievements, blogs, and albums.
  - Upload multiple images per work, achievement, and album section with validation.
  - Secure file handling and validation (JPEG/PNG only).

- **Form Handling & Validation**:

  - Strong server-side validation using **WTForms**.
  - Custom validations for image count, file types, URLs, and required fields.
  - Prevents invalid data from being submitted.

- **Security**:

  - CSRF protection using **Flask-WTF**.
  - Input validation for all forms.
  - Secure handling of file uploads.

- **Responsive & Modern Design**:

  - Dynamic rendering of portfolio content.
  - Mobile-friendly layout.
  - Clean UI for admin and user sections.

- **Optional Features**:
  - Integration with **OpenAI API** for content generation.
  - Multiple file uploads with custom limits.
  - Fully dynamic URLs for portfolio items, blogs, and albums.

---

## Tech Stack

- **Backend**: Python, Flask, Flask-WTF, SQLAlchemy
- **Database**: MySQL / SQLite (switchable for local testing)
- **Frontend**: HTML5, CSS3, JavaScript (optionally Bootstrap)
- **File Handling**: Flask file uploads, secure validation
- **Environment Management**: dotenv for environment variables

---
