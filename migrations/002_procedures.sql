-- Data-access procedures. Every note procedure takes the owner id and filters
-- on it, so no caller can read or change another user's note by id.

DELIMITER $$

CREATE PROCEDURE sp_createUser(IN p_name VARCHAR(80), IN p_email VARCHAR(254), IN p_password VARCHAR(255))
BEGIN
    INSERT INTO tbl_user (user_name, user_email, user_password) VALUES (p_name, p_email, p_password);
    SELECT LAST_INSERT_ID() AS user_id;
END $$

CREATE PROCEDURE sp_getUserByEmail(IN p_email VARCHAR(254))
BEGIN
    SELECT user_id, user_name, user_email, user_password FROM tbl_user WHERE user_email = p_email;
END $$

CREATE PROCEDURE sp_getUser(IN p_user_id BIGINT UNSIGNED)
BEGIN
    SELECT user_id, user_name, user_email, user_password FROM tbl_user WHERE user_id = p_user_id;
END $$

CREATE PROCEDURE sp_getUserNotes(IN p_user_id BIGINT UNSIGNED)
BEGIN
    SELECT note_id, note_user_id, note_title, note_post, note_created, note_updated
      FROM tbl_note
     WHERE note_user_id = p_user_id
     ORDER BY note_updated DESC, note_id DESC;
END $$

CREATE PROCEDURE sp_getNote(IN p_user_id BIGINT UNSIGNED, IN p_note_id BIGINT UNSIGNED)
BEGIN
    SELECT note_id, note_user_id, note_title, note_post, note_created, note_updated
      FROM tbl_note
     WHERE note_user_id = p_user_id AND note_id = p_note_id;
END $$

CREATE PROCEDURE sp_addNote(IN p_user_id BIGINT UNSIGNED, IN p_title VARCHAR(120), IN p_post TEXT)
BEGIN
    INSERT INTO tbl_note (note_user_id, note_title, note_post) VALUES (p_user_id, p_title, p_post);
    SELECT LAST_INSERT_ID() AS note_id;
END $$

CREATE PROCEDURE sp_updateNote(IN p_user_id BIGINT UNSIGNED, IN p_note_id BIGINT UNSIGNED,
                               IN p_title VARCHAR(120), IN p_post TEXT)
BEGIN
    UPDATE tbl_note
       SET note_title = p_title, note_post = p_post, note_updated = NOW()
     WHERE note_user_id = p_user_id AND note_id = p_note_id;
    SELECT ROW_COUNT() AS affected;
END $$

CREATE PROCEDURE sp_deleteNote(IN p_user_id BIGINT UNSIGNED, IN p_note_id BIGINT UNSIGNED)
BEGIN
    DELETE FROM tbl_note WHERE note_user_id = p_user_id AND note_id = p_note_id;
    SELECT ROW_COUNT() AS affected;
END $$

-- p_query is built by the app as '+term* +term*' from word characters only.
CREATE PROCEDURE sp_searchNotes(IN p_user_id BIGINT UNSIGNED, IN p_query VARCHAR(400), IN p_limit INT)
BEGIN
    SELECT note_id, note_user_id, note_title, note_post, note_created, note_updated,
           MATCH (note_title, note_post) AGAINST (p_query IN BOOLEAN MODE) AS score
      FROM tbl_note
     WHERE note_user_id = p_user_id
       AND MATCH (note_title, note_post) AGAINST (p_query IN BOOLEAN MODE)
     ORDER BY score DESC, note_updated DESC, note_id DESC
     LIMIT p_limit;
END $$

DELIMITER ;
