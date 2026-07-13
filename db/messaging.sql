CREATE TABLE IF NOT EXISTS `messaging_conversation` (
  `id` BIGINT NOT NULL AUTO_INCREMENT, `number` VARCHAR(40) NOT NULL,
  `context_key` VARCHAR(150) NOT NULL, `product_id` BIGINT NULL,
  `order_id` BIGINT NULL, `created_by_id` BIGINT NOT NULL,
  `status` VARCHAR(20) NOT NULL DEFAULT 'active',
  `last_message_at` DATETIME(6) NULL, `created_at` DATETIME(6) NOT NULL,
  `updated_at` DATETIME(6) NOT NULL, PRIMARY KEY (`id`),
  UNIQUE KEY `messaging_conversation_number_uniq` (`number`),
  UNIQUE KEY `messaging_conversation_context_uniq` (`context_key`),
  KEY `messaging_conversation_status_last_idx` (`status`,`last_message_at`),
  KEY `messaging_conversation_product_status_idx` (`product_id`,`status`),
  KEY `messaging_conversation_order_status_idx` (`order_id`,`status`),
  CONSTRAINT `messaging_conversation_context_check`
    CHECK ((`product_id` IS NOT NULL AND `order_id` IS NULL) OR (`product_id` IS NULL AND `order_id` IS NOT NULL)),
  CONSTRAINT `messaging_conversation_product_fk` FOREIGN KEY (`product_id`) REFERENCES `products_product` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `messaging_conversation_order_fk` FOREIGN KEY (`order_id`) REFERENCES `commerce_order` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `messaging_conversation_creator_fk` FOREIGN KEY (`created_by_id`) REFERENCES `accounts_user` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `messaging_conversationmember` (
  `id` BIGINT NOT NULL AUTO_INCREMENT, `conversation_id` BIGINT NOT NULL,
  `user_id` BIGINT NOT NULL, `joined_at` DATETIME(6) NOT NULL, PRIMARY KEY (`id`),
  UNIQUE KEY `messaging_conversation_member_uniq` (`conversation_id`,`user_id`),
  KEY `messaging_member_user_conversation_idx` (`user_id`,`conversation_id`),
  CONSTRAINT `messaging_member_conversation_fk` FOREIGN KEY (`conversation_id`) REFERENCES `messaging_conversation` (`id`) ON DELETE CASCADE,
  CONSTRAINT `messaging_member_user_fk` FOREIGN KEY (`user_id`) REFERENCES `accounts_user` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `messaging_message` (
  `id` BIGINT NOT NULL AUTO_INCREMENT, `conversation_id` BIGINT NOT NULL,
  `sender_id` BIGINT NOT NULL, `kind` VARCHAR(20) NOT NULL,
  `text` VARCHAR(2000) NOT NULL, `image` VARCHAR(100) NOT NULL,
  `created_at` DATETIME(6) NOT NULL, PRIMARY KEY (`id`),
  KEY `messaging_message_created_idx` (`created_at`),
  KEY `messaging_message_conversation_id_idx` (`conversation_id`,`id`),
  CONSTRAINT `messaging_message_conversation_fk` FOREIGN KEY (`conversation_id`) REFERENCES `messaging_conversation` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `messaging_message_sender_fk` FOREIGN KEY (`sender_id`) REFERENCES `accounts_user` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `messaging_readcursor` (
  `id` BIGINT NOT NULL AUTO_INCREMENT, `member_id` BIGINT NOT NULL,
  `last_read_message_id` BIGINT NULL, `updated_at` DATETIME(6) NOT NULL,
  PRIMARY KEY (`id`), UNIQUE KEY `messaging_readcursor_member_uniq` (`member_id`),
  CONSTRAINT `messaging_cursor_member_fk` FOREIGN KEY (`member_id`) REFERENCES `messaging_conversationmember` (`id`) ON DELETE CASCADE,
  CONSTRAINT `messaging_cursor_message_fk` FOREIGN KEY (`last_read_message_id`) REFERENCES `messaging_message` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `messaging_userblock` (
  `id` BIGINT NOT NULL AUTO_INCREMENT, `blocker_id` BIGINT NOT NULL,
  `blocked_id` BIGINT NOT NULL, `created_at` DATETIME(6) NOT NULL,
  PRIMARY KEY (`id`), UNIQUE KEY `messaging_user_block_uniq` (`blocker_id`,`blocked_id`),
  CONSTRAINT `messaging_cannot_block_self` CHECK (`blocker_id` <> `blocked_id`),
  CONSTRAINT `messaging_block_blocker_fk` FOREIGN KEY (`blocker_id`) REFERENCES `accounts_user` (`id`) ON DELETE CASCADE,
  CONSTRAINT `messaging_block_blocked_fk` FOREIGN KEY (`blocked_id`) REFERENCES `accounts_user` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `messaging_report` (
  `id` BIGINT NOT NULL AUTO_INCREMENT, `reporter_id` BIGINT NOT NULL,
  `reported_user_id` BIGINT NOT NULL, `conversation_id` BIGINT NOT NULL,
  `message_id` BIGINT NULL, `product_id` BIGINT NULL,
  `reason` VARCHAR(100) NOT NULL, `details` VARCHAR(1000) NOT NULL,
  `status` VARCHAR(20) NOT NULL DEFAULT 'pending',
  `resolution` VARCHAR(1000) NOT NULL, `handled_by_id` BIGINT NULL,
  `handled_at` DATETIME(6) NULL, `created_at` DATETIME(6) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `messaging_report_status_created_idx` (`status`,`created_at`),
  KEY `messaging_report_user_status_idx` (`reported_user_id`,`status`),
  CONSTRAINT `messaging_report_reporter_fk` FOREIGN KEY (`reporter_id`) REFERENCES `accounts_user` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `messaging_report_reported_user_fk` FOREIGN KEY (`reported_user_id`) REFERENCES `accounts_user` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `messaging_report_conversation_fk` FOREIGN KEY (`conversation_id`) REFERENCES `messaging_conversation` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `messaging_report_message_fk` FOREIGN KEY (`message_id`) REFERENCES `messaging_message` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `messaging_report_product_fk` FOREIGN KEY (`product_id`) REFERENCES `products_product` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `messaging_report_operator_fk` FOREIGN KEY (`handled_by_id`) REFERENCES `accounts_user` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
