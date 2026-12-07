-- Term weights for the related-notes explorer. Additive: removing it again is
-- dropping this table and these procedures.

CREATE TABLE tbl_note_term (
    note_id  BIGINT UNSIGNED NOT NULL,
    owner_id BIGINT UNSIGNED NOT NULL,
    term     VARCHAR(64) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
    weight   DOUBLE NOT NULL,
    PRIMARY KEY (note_id, term),
    KEY ix_term_owner (owner_id, term),
    CONSTRAINT fk_term_note FOREIGN KEY (note_id)
        REFERENCES tbl_note (note_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

DELIMITER $$

CREATE PROCEDURE sp_clearIndex(IN p_user_id BIGINT UNSIGNED)
BEGIN
    DELETE FROM tbl_note_term WHERE owner_id = p_user_id;
END $$

-- Inserts only if the note belongs to the owner.
CREATE PROCEDURE sp_addTerm(IN p_user_id BIGINT UNSIGNED, IN p_note_id BIGINT UNSIGNED,
                            IN p_term VARCHAR(64) CHARACTER SET utf8mb4, IN p_weight DOUBLE)
BEGIN
    INSERT INTO tbl_note_term (note_id, owner_id, term, weight)
    SELECT note_id, note_user_id, p_term, p_weight
      FROM tbl_note
     WHERE note_user_id = p_user_id AND note_id = p_note_id;
END $$

CREATE PROCEDURE sp_sharedTerms(IN p_user_id BIGINT UNSIGNED, IN p_note_id BIGINT UNSIGNED)
BEGIN
    SELECT other.note_id, other.term, mine.weight * other.weight AS product
      FROM tbl_note_term AS mine
      JOIN tbl_note_term AS other
        ON other.owner_id = mine.owner_id AND other.term = mine.term AND other.note_id <> mine.note_id
     WHERE mine.owner_id = p_user_id AND mine.note_id = p_note_id;
END $$

CREATE PROCEDURE sp_getUserIds()
BEGIN
    SELECT user_id FROM tbl_user ORDER BY user_id;
END $$

DELIMITER ;
