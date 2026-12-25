CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS citext;

CREATE SCHEMA IF NOT EXISTS identity;
CREATE SCHEMA IF NOT EXISTS catalog;
CREATE SCHEMA IF NOT EXISTS authoring;
CREATE SCHEMA IF NOT EXISTS moderation;
CREATE SCHEMA IF NOT EXISTS enrollment;
CREATE SCHEMA IF NOT EXISTS learning;
CREATE SCHEMA IF NOT EXISTS assessment;
CREATE SCHEMA IF NOT EXISTS certification;
CREATE SCHEMA IF NOT EXISTS goals;
CREATE SCHEMA IF NOT EXISTS reviews;
CREATE SCHEMA IF NOT EXISTS analytics;
CREATE SCHEMA IF NOT EXISTS shared;

CREATE TABLE identity.users (
  user_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  email citext NOT NULL UNIQUE,
  display_name varchar(160) NOT NULL,
  status varchar(24) NOT NULL DEFAULT 'active' CHECK (status IN ('active','suspended','deleted')),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE identity.roles (
  role_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name varchar(32) NOT NULL UNIQUE
);
CREATE TABLE identity.user_roles (
  user_id uuid NOT NULL REFERENCES identity.users(user_id),
  role_id uuid NOT NULL REFERENCES identity.roles(role_id),
  assigned_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (user_id, role_id)
);
CREATE TABLE identity.profiles (
  user_id uuid PRIMARY KEY REFERENCES identity.users(user_id),
  bio text NOT NULL DEFAULT '',
  avatar_url text NOT NULL DEFAULT '',
  career_summary text NOT NULL DEFAULT '',
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE catalog.categories (
  category_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name varchar(120) NOT NULL UNIQUE,
  slug varchar(140) NOT NULL UNIQUE,
  status varchar(24) NOT NULL DEFAULT 'active' CHECK (status IN ('active','archived'))
);
CREATE TABLE catalog.skills (
  skill_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name varchar(120) NOT NULL UNIQUE,
  slug varchar(140) NOT NULL UNIQUE
);
CREATE TABLE authoring.course_drafts (
  draft_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  instructor_id uuid NOT NULL REFERENCES identity.users(user_id),
  title varchar(240) NOT NULL,
  description text NOT NULL,
  status varchar(32) NOT NULL DEFAULT 'draft' CHECK (status IN ('draft','submitted','approved','rejected','archived')),
  version integer NOT NULL DEFAULT 1 CHECK (version >= 1),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE authoring.course_sections (
  section_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  draft_id uuid NOT NULL REFERENCES authoring.course_drafts(draft_id),
  title varchar(240) NOT NULL,
  sort_order integer NOT NULL CHECK (sort_order >= 0),
  UNIQUE (draft_id, sort_order)
);
CREATE TABLE authoring.lessons (
  lesson_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  section_id uuid NOT NULL REFERENCES authoring.course_sections(section_id),
  title varchar(240) NOT NULL,
  lesson_type varchar(24) NOT NULL CHECK (lesson_type IN ('video','document','quiz')),
  sort_order integer NOT NULL CHECK (sort_order >= 0),
  is_required boolean NOT NULL DEFAULT true,
  is_preview boolean NOT NULL DEFAULT false,
  UNIQUE (section_id, sort_order)
);
CREATE TABLE authoring.content_items (
  content_item_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  lesson_id uuid NOT NULL UNIQUE REFERENCES authoring.lessons(lesson_id),
  content_type varchar(24) NOT NULL CHECK (content_type IN ('video','document','quiz')),
  youtube_video_id varchar(32),
  document_url text,
  duration_seconds integer CHECK (duration_seconds IS NULL OR duration_seconds >= 0),
  metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
  CHECK (content_type <> 'video' OR youtube_video_id IS NOT NULL)
);
CREATE TABLE catalog.published_courses (
  course_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  draft_id uuid NOT NULL UNIQUE REFERENCES authoring.course_drafts(draft_id),
  instructor_id uuid NOT NULL REFERENCES identity.users(user_id),
  title varchar(240) NOT NULL,
  subtitle varchar(320) NOT NULL DEFAULT '',
  description text NOT NULL,
  thumbnail_url text NOT NULL DEFAULT '',
  level varchar(24) NOT NULL,
  language varchar(16) NOT NULL DEFAULT 'en',
  status varchar(24) NOT NULL DEFAULT 'published' CHECK (status IN ('published','unpublished','archived')),
  published_at timestamptz NOT NULL DEFAULT now(),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE catalog.course_categories (
  course_id uuid NOT NULL REFERENCES catalog.published_courses(course_id),
  category_id uuid NOT NULL REFERENCES catalog.categories(category_id),
  PRIMARY KEY (course_id, category_id)
);
CREATE TABLE catalog.course_skills (
  course_id uuid NOT NULL REFERENCES catalog.published_courses(course_id),
  skill_id uuid NOT NULL REFERENCES catalog.skills(skill_id),
  PRIMARY KEY (course_id, skill_id)
);
CREATE TABLE catalog.course_learning_outcomes (
  outcome_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  course_id uuid NOT NULL REFERENCES catalog.published_courses(course_id),
  description text NOT NULL,
  sort_order integer NOT NULL CHECK (sort_order >= 0),
  UNIQUE (course_id, sort_order)
);

CREATE TABLE moderation.course_submissions (
  submission_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  draft_id uuid NOT NULL REFERENCES authoring.course_drafts(draft_id),
  submitted_by uuid NOT NULL REFERENCES identity.users(user_id),
  submitted_at timestamptz NOT NULL DEFAULT now(),
  status varchar(24) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','approved','rejected')),
  decision_at timestamptz
);
CREATE TABLE moderation.moderation_decisions (
  decision_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  submission_id uuid NOT NULL REFERENCES moderation.course_submissions(submission_id),
  administrator_id uuid NOT NULL REFERENCES identity.users(user_id),
  decision varchar(24) NOT NULL CHECK (decision IN ('approved','rejected')),
  reason text NOT NULL DEFAULT '',
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE enrollment.enrollments (
  enrollment_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  learner_id uuid NOT NULL REFERENCES identity.users(user_id),
  course_id uuid NOT NULL REFERENCES catalog.published_courses(course_id),
  status varchar(24) NOT NULL DEFAULT 'active' CHECK (status IN ('active','completed','revoked')),
  enrolled_at timestamptz NOT NULL DEFAULT now(),
  completed_at timestamptz,
  UNIQUE (learner_id, course_id)
);
CREATE TABLE enrollment.enrollment_transactions (
  transaction_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  enrollment_id uuid NOT NULL REFERENCES enrollment.enrollments(enrollment_id),
  provider varchar(32) NOT NULL DEFAULT 'simulated',
  provider_reference varchar(160),
  status varchar(24) NOT NULL DEFAULT 'approved',
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (provider, provider_reference)
);
CREATE TABLE learning.lesson_progress (
  progress_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  enrollment_id uuid NOT NULL REFERENCES enrollment.enrollments(enrollment_id),
  lesson_id uuid NOT NULL REFERENCES authoring.lessons(lesson_id),
  client_event_id uuid NOT NULL UNIQUE,
  client_version bigint NOT NULL,
  position_seconds integer NOT NULL DEFAULT 0 CHECK (position_seconds >= 0),
  percent_complete numeric(5,2) NOT NULL DEFAULT 0 CHECK (percent_complete BETWEEN 0 AND 100),
  is_complete boolean NOT NULL DEFAULT false,
  last_activity_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (enrollment_id, lesson_id)
);
CREATE TABLE learning.course_progress (
  course_progress_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  enrollment_id uuid NOT NULL UNIQUE REFERENCES enrollment.enrollments(enrollment_id),
  percent_complete numeric(5,2) NOT NULL DEFAULT 0 CHECK (percent_complete BETWEEN 0 AND 100),
  completed_lessons integer NOT NULL DEFAULT 0 CHECK (completed_lessons >= 0),
  total_required_lessons integer NOT NULL DEFAULT 0 CHECK (total_required_lessons >= 0),
  is_complete boolean NOT NULL DEFAULT false,
  completed_at timestamptz,
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE assessment.quizzes (
  quiz_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  lesson_id uuid NOT NULL UNIQUE REFERENCES authoring.lessons(lesson_id),
  title varchar(240) NOT NULL,
  status varchar(24) NOT NULL DEFAULT 'published'
);
CREATE TABLE assessment.quiz_questions (
  question_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  quiz_id uuid NOT NULL REFERENCES assessment.quizzes(quiz_id),
  question_text text NOT NULL,
  sort_order integer NOT NULL CHECK (sort_order >= 0),
  options jsonb NOT NULL,
  correct_option jsonb NOT NULL,
  UNIQUE (quiz_id, sort_order)
);
CREATE TABLE assessment.assessment_attempts (
  attempt_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  quiz_id uuid NOT NULL REFERENCES assessment.quizzes(quiz_id),
  learner_id uuid NOT NULL REFERENCES identity.users(user_id),
  enrollment_id uuid NOT NULL REFERENCES enrollment.enrollments(enrollment_id),
  score numeric(5,2) NOT NULL CHECK (score BETWEEN 0 AND 100),
  submitted_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE assessment.assessment_answers (
  answer_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  attempt_id uuid NOT NULL REFERENCES assessment.assessment_attempts(attempt_id),
  question_id uuid NOT NULL REFERENCES assessment.quiz_questions(question_id),
  selected_option jsonb,
  is_correct boolean NOT NULL,
  UNIQUE (attempt_id, question_id)
);
CREATE TABLE certification.certificates (
  certificate_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  learner_id uuid NOT NULL REFERENCES identity.users(user_id),
  course_id uuid NOT NULL REFERENCES catalog.published_courses(course_id),
  certificate_number varchar(80) NOT NULL UNIQUE,
  issued_at timestamptz NOT NULL DEFAULT now(),
  verification_status varchar(24) NOT NULL DEFAULT 'valid',
  UNIQUE (learner_id, course_id)
);
CREATE TABLE goals.learner_goals (
  goal_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  learner_id uuid NOT NULL REFERENCES identity.users(user_id),
  goal_type varchar(32) NOT NULL,
  title varchar(200) NOT NULL,
  description text NOT NULL DEFAULT '',
  target_date date,
  status varchar(24) NOT NULL DEFAULT 'active',
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE reviews.course_reviews (
  review_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  course_id uuid NOT NULL REFERENCES catalog.published_courses(course_id),
  learner_id uuid NOT NULL REFERENCES identity.users(user_id),
  enrollment_id uuid NOT NULL REFERENCES enrollment.enrollments(enrollment_id),
  rating smallint NOT NULL CHECK (rating BETWEEN 1 AND 5),
  review_text text NOT NULL DEFAULT '',
  status varchar(24) NOT NULL DEFAULT 'pending',
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (course_id, learner_id)
);
CREATE TABLE shared.outbox_events (
  event_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  event_type varchar(120) NOT NULL,
  schema_version integer NOT NULL DEFAULT 1,
  aggregate_type varchar(80) NOT NULL,
  aggregate_id uuid NOT NULL,
  payload jsonb NOT NULL,
  occurred_at timestamptz NOT NULL DEFAULT now(),
  published_at timestamptz,
  status varchar(24) NOT NULL DEFAULT 'pending',
  attempt_count integer NOT NULL DEFAULT 0
);

CREATE INDEX idx_courses_status_published ON catalog.published_courses(status, published_at DESC);
CREATE INDEX idx_drafts_instructor_status ON authoring.course_drafts(instructor_id, status);
CREATE INDEX idx_enrollments_learner_status ON enrollment.enrollments(learner_id, status);
CREATE INDEX idx_progress_enrollment_activity ON learning.lesson_progress(enrollment_id, last_activity_at DESC);
CREATE INDEX idx_reviews_course_status ON reviews.course_reviews(course_id, status, created_at DESC);
CREATE INDEX idx_outbox_pending ON shared.outbox_events(status, occurred_at);
