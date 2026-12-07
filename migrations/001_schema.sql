-- Users and their private notes. Requires MySQL 5.7+ (InnoDB FULLTEXT, utf8mb4 keys).

CREATE TABLE tbl_user (
    user_id       BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    user_name     VARCHAR(80)     NOT NULL,
    user_email    VARCHAR(254)    NOT NULL,
    user_password VARCHAR(255)    NOT NULL,
    user_created  DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id),
    UNIQUE KEY uq_user_email (user_email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE tbl_note (
    note_id      BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    note_user_id BIGINT UNSIGNED NOT NULL,
    note_title   VARCHAR(120)    NOT NULL,
    note_post    TEXT            NOT NULL,
    note_created DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    note_updated DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (note_id),
    KEY ix_note_owner_updated (note_user_id, note_updated),
    FULLTEXT KEY ft_note_text (note_title, note_post),
    CONSTRAINT fk_note_user FOREIGN KEY (note_user_id)
        REFERENCES tbl_user (user_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
