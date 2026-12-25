INSERT INTO goals.career_paths (career_path_id, title, description)
VALUES ('00000000-0000-0000-0000-000000000201', 'AI Product Engineer', 'Build practical product engineering skills with AI and modern backend foundations.')
ON CONFLICT (career_path_id) DO NOTHING;
INSERT INTO goals.career_path_courses (career_path_id, course_id, sort_order)
VALUES ('00000000-0000-0000-0000-000000000201', '00000000-0000-0000-0000-000000000071', 0)
ON CONFLICT DO NOTHING;
INSERT INTO goals.learner_goals (goal_id, learner_id, goal_type, title, description)
VALUES ('00000000-0000-0000-0000-000000000202', '00000000-0000-0000-0000-000000000001', 'career', 'Become an AI Product Engineer', 'Build the skills needed to design and deliver AI-powered products.')
ON CONFLICT (goal_id) DO NOTHING;
INSERT INTO goals.learner_goal_courses (goal_id, course_id, source)
VALUES ('00000000-0000-0000-0000-000000000202', '00000000-0000-0000-0000-000000000071', 'career_path')
ON CONFLICT DO NOTHING;
