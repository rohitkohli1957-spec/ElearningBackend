INSERT INTO assessment.quizzes (quiz_id, lesson_id, title)
VALUES ('00000000-0000-0000-0000-000000000301', '00000000-0000-0000-0000-000000000062', 'Python Foundations Checkpoint')
ON CONFLICT (quiz_id) DO NOTHING;
INSERT INTO assessment.quiz_questions (question_id, quiz_id, question_text, sort_order, options, correct_option)
VALUES
  ('00000000-0000-0000-0000-000000000311', '00000000-0000-0000-0000-000000000301', 'Which tool provides data validation models?', 0, '["Pydantic", "SQLite", "Git"]', '"Pydantic"'),
  ('00000000-0000-0000-0000-000000000312', '00000000-0000-0000-0000-000000000301', 'Which identifier makes a retry safe?', 1, '["Client event ID", "Display name", "Course color"]', '"Client event ID"')
ON CONFLICT (question_id) DO NOTHING;

CREATE TABLE IF NOT EXISTS catalog.course_related_courses (
  course_id uuid NOT NULL REFERENCES catalog.published_courses(course_id),
  related_course_id uuid NOT NULL REFERENCES catalog.published_courses(course_id),
  relation_type varchar(24) NOT NULL DEFAULT 'related',
  PRIMARY KEY (course_id, related_course_id),
  CHECK (course_id <> related_course_id)
);
