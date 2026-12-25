BEGIN;

-- Development-only deterministic demo data. Do not run in production.
INSERT INTO identity.users (user_id, email, display_name)
VALUES
  ('00000000-0000-0000-0000-000000000001', 'learner.demo@learnerly.local', 'Jordan Learner'),
  ('00000000-0000-0000-0000-000000000002', 'instructor.demo@learnerly.local', 'Dr. Elena Vance'),
  ('00000000-0000-0000-0000-000000000003', 'admin.demo@learnerly.local', 'Learnerly Admin')
ON CONFLICT (user_id) DO NOTHING;

INSERT INTO identity.roles (role_id, name)
VALUES
  ('00000000-0000-0000-0000-000000000011', 'learner'),
  ('00000000-0000-0000-0000-000000000012', 'instructor'),
  ('00000000-0000-0000-0000-000000000013', 'administrator')
ON CONFLICT (role_id) DO NOTHING;

INSERT INTO identity.user_roles (user_id, role_id)
VALUES
  ('00000000-0000-0000-0000-000000000001', '00000000-0000-0000-0000-000000000011'),
  ('00000000-0000-0000-0000-000000000002', '00000000-0000-0000-0000-000000000012'),
  ('00000000-0000-0000-0000-000000000003', '00000000-0000-0000-0000-000000000013')
ON CONFLICT DO NOTHING;

INSERT INTO identity.profiles (user_id, bio, career_summary)
VALUES
  ('00000000-0000-0000-0000-000000000001', 'Demo learner profile', 'Building a career in product engineering.'),
  ('00000000-0000-0000-0000-000000000002', 'Principal AI Architect and instructor', 'Helping learners build practical software skills.')
ON CONFLICT (user_id) DO NOTHING;

INSERT INTO catalog.categories (category_id, name, slug)
VALUES
  ('00000000-0000-0000-0000-000000000021', 'AI and Data Science', 'ai-data-science'),
  ('00000000-0000-0000-0000-000000000022', 'Flutter and Mobile', 'flutter-mobile'),
  ('00000000-0000-0000-0000-000000000023', 'Cloud Architecture', 'cloud-architecture')
ON CONFLICT (category_id) DO NOTHING;

INSERT INTO catalog.skills (skill_id, name, slug)
VALUES
  ('00000000-0000-0000-0000-000000000031', 'Python', 'python'),
  ('00000000-0000-0000-0000-000000000032', 'FastAPI', 'fastapi'),
  ('00000000-0000-0000-0000-000000000033', 'Vector Search', 'vector-search'),
  ('00000000-0000-0000-0000-000000000034', 'Flutter', 'flutter')
ON CONFLICT (skill_id) DO NOTHING;

INSERT INTO authoring.course_drafts (draft_id, instructor_id, title, description, status)
VALUES ('00000000-0000-0000-0000-000000000041', '00000000-0000-0000-0000-000000000002', 'Applied Python and AI Engineering', 'Build production-ready AI workflows, vector pipelines, and LLM integrations using modern Python.', 'approved')
ON CONFLICT (draft_id) DO NOTHING;

INSERT INTO authoring.course_sections (section_id, draft_id, title, sort_order)
VALUES
  ('00000000-0000-0000-0000-000000000051', '00000000-0000-0000-0000-000000000041', 'Python Foundations for AI', 0),
  ('00000000-0000-0000-0000-000000000052', '00000000-0000-0000-0000-000000000041', 'Embeddings and Vector Pipelines', 1)
ON CONFLICT (section_id) DO NOTHING;

INSERT INTO authoring.lessons (lesson_id, section_id, title, lesson_type, sort_order, is_preview)
VALUES
  ('00000000-0000-0000-0000-000000000061', '00000000-0000-0000-0000-000000000051', 'Environment and Async Setup', 'video', 0, true),
  ('00000000-0000-0000-0000-000000000062', '00000000-0000-0000-0000-000000000051', 'Typed Schemas with Pydantic', 'video', 1, false),
  ('00000000-0000-0000-0000-000000000063', '00000000-0000-0000-0000-000000000052', 'Embeddings and Retrieval', 'video', 0, false)
ON CONFLICT (lesson_id) DO NOTHING;

INSERT INTO authoring.content_items (lesson_id, content_type, youtube_video_id, duration_seconds, metadata)
VALUES
  ('00000000-0000-0000-0000-000000000061', 'video', 'YOJBJtIdovU', 165, '{"provider":"youtube","attribution":"Big Buck Bunny demo video"}'),
  ('00000000-0000-0000-0000-000000000062', 'video', 'YOJBJtIdovU', 1120, '{"provider":"youtube"}'),
  ('00000000-0000-0000-0000-000000000063', 'video', 'YOJBJtIdovU', 1380, '{"provider":"youtube"}')
ON CONFLICT (lesson_id) DO NOTHING;

INSERT INTO catalog.published_courses (course_id, draft_id, instructor_id, title, subtitle, description, thumbnail_url, level, language)
VALUES ('00000000-0000-0000-0000-000000000071', '00000000-0000-0000-0000-000000000041', '00000000-0000-0000-0000-000000000002', 'Applied Python and AI Engineering', 'Build production-ready AI workflows', 'Build production-ready AI workflows, vector pipelines, and LLM integrations using modern Python.', 'https://images.unsplash.com/photo-1516321318423-f06f85e504b3', 'Intermediate', 'en')
ON CONFLICT (course_id) DO NOTHING;

INSERT INTO catalog.course_categories (course_id, category_id)
VALUES ('00000000-0000-0000-0000-000000000071', '00000000-0000-0000-0000-000000000021')
ON CONFLICT DO NOTHING;
INSERT INTO catalog.course_skills (course_id, skill_id)
VALUES
  ('00000000-0000-0000-0000-000000000071', '00000000-0000-0000-0000-000000000031'),
  ('00000000-0000-0000-0000-000000000071', '00000000-0000-0000-0000-000000000032'),
  ('00000000-0000-0000-0000-000000000071', '00000000-0000-0000-0000-000000000033')
ON CONFLICT DO NOTHING;
INSERT INTO catalog.course_learning_outcomes (course_id, description, sort_order)
VALUES
  ('00000000-0000-0000-0000-000000000071', 'Design structured prompt pipelines with deterministic outputs.', 0),
  ('00000000-0000-0000-0000-000000000071', 'Build retrieval-augmented generation services.', 1),
  ('00000000-0000-0000-0000-000000000071', 'Evaluate model accuracy, latency, and cost.', 2)
ON CONFLICT DO NOTHING;

INSERT INTO enrollment.enrollments (enrollment_id, learner_id, course_id, status)
VALUES ('00000000-0000-0000-0000-000000000081', '00000000-0000-0000-0000-000000000001', '00000000-0000-0000-0000-000000000071', 'active')
ON CONFLICT (enrollment_id) DO NOTHING;
INSERT INTO enrollment.enrollment_transactions (transaction_id, enrollment_id, provider_reference)
VALUES ('00000000-0000-0000-0000-000000000091', '00000000-0000-0000-0000-000000000081', 'demo-enrollment-001')
ON CONFLICT (transaction_id) DO NOTHING;
INSERT INTO learning.lesson_progress (enrollment_id, lesson_id, client_event_id, client_version, position_seconds, percent_complete, is_complete)
VALUES ('00000000-0000-0000-0000-000000000081', '00000000-0000-0000-0000-000000000061', '00000000-0000-0000-0000-000000000101', 1, 108, 68, false)
ON CONFLICT (client_event_id) DO NOTHING;
INSERT INTO learning.course_progress (enrollment_id, percent_complete, completed_lessons, total_required_lessons, is_complete)
VALUES ('00000000-0000-0000-0000-000000000081', 33.33, 1, 3, false)
ON CONFLICT (enrollment_id) DO NOTHING;

COMMIT;
