-- accounts.User 的 MySQL 8 参考结构；Django migration 是唯一执行源。
CREATE TABLE IF NOT EXISTS `accounts_user` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `password` varchar(128) NOT NULL,
  `last_login` datetime(6) DEFAULT NULL,
  `is_superuser` tinyint(1) NOT NULL,
  `username` varchar(150) NOT NULL,
  `first_name` varchar(150) NOT NULL,
  `last_name` varchar(150) NOT NULL,
  `nickname` varchar(50) NOT NULL,
  `avatar` varchar(100) NOT NULL,
  `email` varchar(254) NOT NULL,
  `phone` varchar(20) DEFAULT NULL,
  `phone_verified` tinyint(1) NOT NULL DEFAULT 0,
  `account_status` varchar(20) NOT NULL DEFAULT 'normal',
  `is_staff` tinyint(1) NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `date_joined` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `accounts_user_username_uniq` (`username`),
  UNIQUE KEY `accounts_user_email_uniq` (`email`),
  UNIQUE KEY `accounts_user_phone_uniq` (`phone`),
  KEY `accounts_user_account_status_idx` (`account_status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
  COMMENT='叠鱼 custom user';

-- 用户与用户组、权限的中间表由 accounts 迁移创建，不应手工重复创建。

CREATE TABLE IF NOT EXISTS `accounts_identityverification` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `user_id` bigint NOT NULL,
  `real_name` varchar(100) NOT NULL,
  `document_type` varchar(20) NOT NULL,
  `document_number_encrypted` longtext NOT NULL,
  `document_number_hash` varchar(64) NOT NULL,
  `document_front` varchar(100) NOT NULL,
  `document_back` varchar(100) NOT NULL,
  `status` varchar(20) NOT NULL DEFAULT 'draft',
  `rejection_reason` varchar(500) NOT NULL,
  `submitted_at` datetime(6) DEFAULT NULL,
  `reviewed_at` datetime(6) DEFAULT NULL,
  `reviewed_by_id` bigint DEFAULT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `accounts_identity_user_uniq` (`user_id`),
  UNIQUE KEY `accounts_identity_document_hash_uniq` (`document_number_hash`),
  KEY `accounts_identity_status_idx` (`status`),
  CONSTRAINT `accounts_identity_user_fk` FOREIGN KEY (`user_id`)
    REFERENCES `accounts_user` (`id`) ON DELETE CASCADE,
  CONSTRAINT `accounts_identity_reviewer_fk` FOREIGN KEY (`reviewed_by_id`)
    REFERENCES `accounts_user` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `accounts_shippingaddress` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `user_id` bigint NOT NULL,
  `recipient_name` varchar(50) NOT NULL,
  `phone` varchar(20) NOT NULL,
  `region_id` bigint NOT NULL,
  `detail` varchar(255) NOT NULL,
  `postal_code` varchar(12) NOT NULL,
  `is_default` tinyint(1) NOT NULL DEFAULT 0,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `accounts_address_user_default_idx` (`user_id`, `is_default`),
  CONSTRAINT `accounts_address_user_fk` FOREIGN KEY (`user_id`)
    REFERENCES `accounts_user` (`id`) ON DELETE CASCADE,
  CONSTRAINT `accounts_address_region_fk` FOREIGN KEY (`region_id`)
    REFERENCES `catalog_region` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `accounts_identityreviewlog` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `verification_id` bigint NOT NULL,
  `reviewer_id` bigint NOT NULL,
  `result` varchar(20) NOT NULL,
  `reason` varchar(500) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  CONSTRAINT `accounts_identity_log_verification_fk`
    FOREIGN KEY (`verification_id`) REFERENCES `accounts_identityverification` (`id`)
    ON DELETE RESTRICT,
  CONSTRAINT `accounts_identity_log_reviewer_fk`
    FOREIGN KEY (`reviewer_id`) REFERENCES `accounts_user` (`id`)
    ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `accounts_creditaccount` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `user_id` bigint NOT NULL,
  `score` int NOT NULL DEFAULT 100,
  `updated_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `accounts_credit_user_uniq` (`user_id`),
  CONSTRAINT `accounts_credit_user_fk` FOREIGN KEY (`user_id`)
    REFERENCES `accounts_user` (`id`) ON DELETE CASCADE,
  CONSTRAINT `accounts_credit_score_nonnegative` CHECK (`score` >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `accounts_creditentry` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `account_id` bigint NOT NULL,
  `delta` int NOT NULL,
  `balance` int UNSIGNED NOT NULL,
  `source` varchar(20) NOT NULL,
  `reason` varchar(255) NOT NULL,
  `reference` varchar(100) NOT NULL,
  `created_by_id` bigint DEFAULT NULL,
  `created_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `accounts_credit_account_created_idx` (`account_id`, `created_at`),
  CONSTRAINT `accounts_credit_entry_account_fk` FOREIGN KEY (`account_id`)
    REFERENCES `accounts_creditaccount` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `accounts_credit_entry_creator_fk` FOREIGN KEY (`created_by_id`)
    REFERENCES `accounts_user` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `accounts_usertradestat` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `user_id` bigint NOT NULL,
  `bought_count` int UNSIGNED NOT NULL DEFAULT 0,
  `sold_count` int UNSIGNED NOT NULL DEFAULT 0,
  `bought_amount` decimal(14,2) NOT NULL DEFAULT 0,
  `sold_amount` decimal(14,2) NOT NULL DEFAULT 0,
  `positive_reviews` int UNSIGNED NOT NULL DEFAULT 0,
  `review_count` int UNSIGNED NOT NULL DEFAULT 0,
  `updated_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `accounts_trade_stat_user_uniq` (`user_id`),
  CONSTRAINT `accounts_trade_stat_user_fk` FOREIGN KEY (`user_id`)
    REFERENCES `accounts_user` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
