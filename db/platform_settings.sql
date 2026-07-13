CREATE TABLE IF NOT EXISTS `platform_settings_platformsetting` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `site_name` VARCHAR(50) NOT NULL DEFAULT '叠鱼',
  `logo` VARCHAR(100) NOT NULL,
  `customer_service` VARCHAR(100) NOT NULL,
  `default_shipping_fee` DECIMAL(8,2) NOT NULL DEFAULT 0,
  `order_payment_timeout_minutes` INT UNSIGNED NOT NULL DEFAULT 30,
  `auto_receive_days` INT UNSIGNED NOT NULL DEFAULT 7,
  `after_sale_days` INT UNSIGNED NOT NULL DEFAULT 7,
  `updated_at` DATETIME(6) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `platform_settings_sensitiveword` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `word` VARCHAR(100) NOT NULL,
  `replacement` VARCHAR(100) NOT NULL DEFAULT '***',
  `is_enabled` BOOLEAN NOT NULL DEFAULT TRUE,
  `created_at` DATETIME(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `platform_sensitiveword_word_uniq` (`word`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `platform_settings_featureflag` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `key` VARCHAR(80) NOT NULL,
  `name` VARCHAR(100) NOT NULL,
  `is_enabled` BOOLEAN NOT NULL DEFAULT FALSE,
  `description` VARCHAR(255) NOT NULL,
  `updated_at` DATETIME(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `platform_featureflag_key_uniq` (`key`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `platform_settings_purchasenotice` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `version` VARCHAR(30) NOT NULL,
  `title` VARCHAR(100) NOT NULL,
  `content` LONGTEXT NOT NULL,
  `is_active` BOOLEAN NOT NULL DEFAULT FALSE,
  `created_at` DATETIME(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `platform_purchasenotice_version_uniq` (`version`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `platform_settings_banner` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `title` VARCHAR(100) NOT NULL,
  `subtitle` VARCHAR(200) NOT NULL,
  `image` VARCHAR(100) NOT NULL,
  `target_path` VARCHAR(500) NOT NULL,
  `starts_at` DATETIME(6) NULL,
  `ends_at` DATETIME(6) NULL,
  `sort_order` INT UNSIGNED NOT NULL DEFAULT 0,
  `is_enabled` BOOLEAN NOT NULL DEFAULT TRUE,
  `created_at` DATETIME(6) NOT NULL,
  `updated_at` DATETIME(6) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `platform_banner_enabled_sort_idx` (`is_enabled`, `sort_order`),
  KEY `platform_banner_starts_idx` (`starts_at`),
  KEY `platform_banner_ends_idx` (`ends_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `platform_settings_announcement` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `title` VARCHAR(150) NOT NULL,
  `body` LONGTEXT NOT NULL,
  `placement` VARCHAR(20) NOT NULL DEFAULT 'global',
  `target_path` VARCHAR(500) NOT NULL,
  `starts_at` DATETIME(6) NULL,
  `ends_at` DATETIME(6) NULL,
  `sort_order` INT UNSIGNED NOT NULL DEFAULT 0,
  `is_enabled` BOOLEAN NOT NULL DEFAULT TRUE,
  `created_at` DATETIME(6) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `platform_announcement_placement_sort_idx` (`placement`, `is_enabled`, `sort_order`),
  KEY `platform_announcement_starts_idx` (`starts_at`),
  KEY `platform_announcement_ends_idx` (`ends_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `platform_settings_recommendationslot` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `code` VARCHAR(30) NOT NULL,
  `title` VARCHAR(100) NOT NULL,
  `strategy` VARCHAR(30) NOT NULL DEFAULT 'manual',
  `max_items` SMALLINT UNSIGNED NOT NULL DEFAULT 8,
  `is_enabled` BOOLEAN NOT NULL DEFAULT TRUE,
  `sort_order` INT UNSIGNED NOT NULL DEFAULT 0,
  `updated_at` DATETIME(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `platform_recommendation_code_uniq` (`code`),
  KEY `platform_recommendation_enabled_sort_idx` (`is_enabled`, `sort_order`),
  CONSTRAINT `platform_recommendation_max_items` CHECK (`max_items` BETWEEN 1 AND 30)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `platform_settings_recommendationslot_products` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `recommendationslot_id` BIGINT NOT NULL,
  `product_id` BIGINT NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `platform_slot_product_uniq` (`recommendationslot_id`, `product_id`),
  CONSTRAINT `platform_slot_product_slot_fk` FOREIGN KEY (`recommendationslot_id`)
    REFERENCES `platform_settings_recommendationslot` (`id`) ON DELETE CASCADE,
  CONSTRAINT `platform_slot_product_product_fk` FOREIGN KEY (`product_id`)
    REFERENCES `products_product` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `platform_settings_productfaq` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `category_id` BIGINT NULL,
  `question` VARCHAR(255) NOT NULL,
  `answer` LONGTEXT NOT NULL,
  `sort_order` INT UNSIGNED NOT NULL DEFAULT 0,
  `is_enabled` BOOLEAN NOT NULL DEFAULT TRUE,
  `created_at` DATETIME(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `platform_faq_category_question_uniq` (`category_id`, `question`),
  KEY `platform_faq_category_enabled_sort_idx` (`category_id`, `is_enabled`, `sort_order`),
  CONSTRAINT `platform_faq_category_fk` FOREIGN KEY (`category_id`)
    REFERENCES `catalog_category` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
