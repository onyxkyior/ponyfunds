-- =====================================================================
-- Pony Funds: database features for Insights and the change log
-- Run after schema.sql (scripts/setup_local.py and scripts/init_db.py do this).
-- Safe to run again on an existing database: nothing here deletes data.
--
--   1. listing_changes       a table that keeps a history of every listing change
--   2. three triggers        MySQL fills listing_changes by itself on every
--                            add, edit, or delete of a listing
--   3. application_status_history + two triggers: a dated history of each
--      student's application status (Saved -> Applying -> Applied)
--   4. v_listing_engagement  a saved view: each listing with how many students
--                            saved it, are applying, or have applied
--
-- Who made a change: the app runs  SET @pony_actor = <admin user_id>  right
-- before an admin changes a listing. Changes made outside the app (for example
-- the setup script loading the sample catalog) are logged with no admin.
-- =====================================================================

CREATE TABLE IF NOT EXISTS listing_changes (
    change_id      INT          NOT NULL AUTO_INCREMENT,
    scholarship_id INT          NOT NULL,     -- no foreign key: the history outlives a deleted listing
    title          VARCHAR(200) NOT NULL,
    action         ENUM('Added','Edited','Deleted') NOT NULL,
    details        VARCHAR(600) NULL,
    changed_by     INT          NULL,         -- users.user_id of the admin, NULL = setup or import script
    changed_at     TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (change_id),
    KEY ix_changes_when (changed_at),
    KEY ix_changes_listing (scholarship_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

DROP TRIGGER IF EXISTS trg_listing_added;

CREATE TRIGGER trg_listing_added AFTER INSERT ON scholarships FOR EACH ROW
  INSERT INTO listing_changes (scholarship_id, title, action, details, changed_by)
  VALUES (NEW.scholarship_id, NEW.title, 'Added',
          CONCAT_WS(', ', NEW.funding_type,
                    IF(NEW.award_amount IS NULL, 'amount not published', CONCAT('$', FORMAT(NEW.award_amount, 0))),
                    IF(NEW.deadline IS NULL, 'deadline not published', CONCAT('due ', NEW.deadline))),
          @pony_actor);

DROP TRIGGER IF EXISTS trg_listing_edited;

CREATE TRIGGER trg_listing_edited AFTER UPDATE ON scholarships FOR EACH ROW
  INSERT INTO listing_changes (scholarship_id, title, action, details, changed_by)
  VALUES (NEW.scholarship_id, NEW.title, 'Edited',
          COALESCE(NULLIF(CONCAT_WS('; ',
            IF(OLD.title <=> NEW.title, NULL, CONCAT('title was "', OLD.title, '"')),
            IF(OLD.award_amount <=> NEW.award_amount, NULL,
               CONCAT('amount ', IFNULL(CONCAT('$', FORMAT(OLD.award_amount, 0)), 'not published'),
                      ' -> ', IFNULL(CONCAT('$', FORMAT(NEW.award_amount, 0)), 'not published'))),
            IF(OLD.deadline <=> NEW.deadline, NULL,
               CONCAT('deadline ', IFNULL(OLD.deadline, 'not published'), ' -> ', IFNULL(NEW.deadline, 'not published'))),
            IF(OLD.funding_type <=> NEW.funding_type, NULL, CONCAT('type ', OLD.funding_type, ' -> ', NEW.funding_type)),
            IF(OLD.consideration_method <=> NEW.consideration_method, NULL,
               CONCAT('how considered ', OLD.consideration_method, ' -> ', NEW.consideration_method)),
            IF(OLD.eligibility_status <=> NEW.eligibility_status, NULL,
               CONCAT('status ', OLD.eligibility_status, ' -> ', NEW.eligibility_status))
          ), ''), 'other details saved'),
          @pony_actor);

DROP TRIGGER IF EXISTS trg_listing_deleted;

CREATE TRIGGER trg_listing_deleted AFTER DELETE ON scholarships FOR EACH ROW
  INSERT INTO listing_changes (scholarship_id, title, action, details, changed_by)
  VALUES (OLD.scholarship_id, OLD.title, 'Deleted', 'listing and its student saves removed', @pony_actor);

-- Student application records: every status a saved award has been in, with the date.
-- Filled by two triggers on saved_scholarships, so the history can never be skipped by app code.
CREATE TABLE IF NOT EXISTS application_status_history (
    history_id  INT       NOT NULL AUTO_INCREMENT,
    saved_id    INT       NOT NULL,
    old_status  VARCHAR(30) NULL,                -- NULL = the award was just saved
    new_status  VARCHAR(30) NOT NULL,
    changed_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (history_id),
    KEY ix_history_saved (saved_id, changed_at),
    CONSTRAINT fk_history_saved FOREIGN KEY (saved_id) REFERENCES saved_scholarships (saved_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

DROP TRIGGER IF EXISTS trg_saved_added;

CREATE TRIGGER trg_saved_added AFTER INSERT ON saved_scholarships FOR EACH ROW
  INSERT INTO application_status_history (saved_id, old_status, new_status) VALUES (NEW.saved_id, NULL, NEW.status);

DROP TRIGGER IF EXISTS trg_saved_status_changed;

CREATE TRIGGER trg_saved_status_changed AFTER UPDATE ON saved_scholarships FOR EACH ROW
  INSERT INTO application_status_history (saved_id, old_status, new_status)
  SELECT NEW.saved_id, OLD.status, NEW.status FROM DUAL WHERE NOT (OLD.status <=> NEW.status);

-- One row per listing with its engagement counts. Used by the Insights page.
CREATE OR REPLACE VIEW v_listing_engagement AS
SELECT s.scholarship_id, s.title, s.provider, s.funding_type, s.consideration_method,
       s.award_amount, s.deadline, s.is_sample,
       COUNT(ss.saved_id)                                                         AS saves,
       COALESCE(SUM(ss.status = 'Applying'), 0)                                   AS applying,
       COALESCE(SUM(ss.status IN ('Applied', 'Applied for admission')), 0)        AS applied,
       COALESCE(SUM(ss.status = 'Contacted department'), 0)                       AS contacted
  FROM scholarships s
  LEFT JOIN saved_scholarships ss ON ss.scholarship_id = s.scholarship_id
 GROUP BY s.scholarship_id, s.title, s.provider, s.funding_type, s.consideration_method,
          s.award_amount, s.deadline, s.is_sample;
