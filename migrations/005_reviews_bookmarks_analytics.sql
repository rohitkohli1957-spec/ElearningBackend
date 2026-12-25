CREATE TABLE reviews.course_bookmarks (
  learner_id uuid NOT NULL REFERENCES identity.users(user_id),
  course_id uuid NOT NULL REFERENCES catalog.published_courses(course_id),
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (learner_id, course_id)
);
CREATE TABLE analytics.course_views (
  view_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  course_id uuid NOT NULL REFERENCES catalog.published_courses(course_id),
  learner_id uuid REFERENCES identity.users(user_id),
  viewed_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE analytics.course_metrics_daily (
  metric_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  course_id uuid NOT NULL REFERENCES catalog.published_courses(course_id),
  metric_date date NOT NULL,
  views bigint NOT NULL DEFAULT 0,
  enrollments bigint NOT NULL DEFAULT 0,
  active_learners bigint NOT NULL DEFAULT 0,
  completions bigint NOT NULL DEFAULT 0,
  certificates_issued bigint NOT NULL DEFAULT 0,
  average_rating numeric(3,2),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (course_id, metric_date)
);
CREATE INDEX idx_course_views_course_time ON analytics.course_views(course_id, viewed_at DESC);
