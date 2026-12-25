CREATE TABLE goals.career_paths (
  career_path_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  title varchar(200) NOT NULL,
  description text NOT NULL DEFAULT '',
  status varchar(24) NOT NULL DEFAULT 'active' CHECK (status IN ('active','archived')),
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE goals.career_path_courses (
  career_path_id uuid NOT NULL REFERENCES goals.career_paths(career_path_id),
  course_id uuid NOT NULL REFERENCES catalog.published_courses(course_id),
  sort_order integer NOT NULL CHECK (sort_order >= 0),
  PRIMARY KEY (career_path_id, course_id),
  UNIQUE (career_path_id, sort_order)
);
CREATE TABLE goals.learner_goal_courses (
  goal_id uuid NOT NULL REFERENCES goals.learner_goals(goal_id),
  course_id uuid NOT NULL REFERENCES catalog.published_courses(course_id),
  source varchar(24) NOT NULL DEFAULT 'manual',
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (goal_id, course_id)
);
