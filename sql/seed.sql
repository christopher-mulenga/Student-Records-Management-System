BEGIN;

INSERT INTO courses (course_code, course_name, credits, department) VALUES
  ('CS101', 'Introduction to Computer Science', 3, 'Computer Science'),
  ('MATH201', 'Calculus I', 4, 'Mathematics'),
  ('ENG105', 'Academic Writing', 2, 'Humanities'),
  ('PHY110', 'General Physics', 4, 'Physics');

INSERT INTO students
  (registration_number, first_name, last_name, gender, date_of_birth,
   email, phone, city, country, registration_date, status)
VALUES
  ('STU-2024-0001', 'Amina', 'Yusuf', 'Female', '2002-04-15',
   'amina.yusuf@example.com', '+254700000001', 'Nairobi', 'Kenya', '2024-01-10', 'Active'),
  ('STU-2024-0002', 'Kwame', 'Mensah', 'Male', '2001-11-02',
   'kwame.mensah@example.com', '+233240000002', 'Accra', 'Ghana', '2024-01-12', 'Active'),
  ('STU-2024-0003', 'Zanele', 'Dlamini', 'Female', '2003-07-22',
   'zanele.dlamini@example.com', '+27820000003', 'Durban', 'South Africa', '2024-02-01', 'Active'),
  ('STU-2024-0004', 'Tendai', 'Moyo', 'Male', '2000-09-30',
   NULL, NULL, 'Harare', 'Zimbabwe', '2024-02-15', 'Inactive');

-- Enrollments: student 1 in CS101 & MATH201; student 2 in CS101; student 3 in ENG105
INSERT INTO enrollments (student_id, course_id, grade) VALUES
  (1, 1, 'A'),
  (1, 2, NULL),
  (2, 1, 'B'),
  (3, 3, NULL);

COMMIT;