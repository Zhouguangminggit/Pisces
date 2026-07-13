CREATE TABLE IF NOT EXISTS `products_product` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `seller_id` BIGINT NOT NULL,
  `category_id` BIGINT NOT NULL,
  `defect_level_id` BIGINT NOT NULL,
  `region_id` BIGINT NOT NULL,
  `title` VARCHAR(100) NOT NULL,
  `description` LONGTEXT NOT NULL,
  `defect_description` LONGTEXT NOT NULL,
  `functional_status` LONGTEXT NOT NULL,
  `usage_history` LONGTEXT NOT NULL,
  `transfer_count` SMALLINT UNSIGNED NOT NULL,
  `price` DECIMAL(12,2) NOT NULL,
  `original_price` DECIMAL(12,2) NULL,
  `purchase_channel` VARCHAR(100) NOT NULL,
  `shipping_method` VARCHAR(20) NOT NULL DEFAULT 'delivery',
  `status` VARCHAR(20) NOT NULL DEFAULT 'draft',
  `rejection_reason` VARCHAR(500) NOT NULL,
  `violation_reason` VARCHAR(500) NOT NULL,
  `submitted_at` DATETIME(6) NULL,
  `reviewed_at` DATETIME(6) NULL,
  `published_at` DATETIME(6) NULL,
  `locked_at` DATETIME(6) NULL,
  `sold_at` DATETIME(6) NULL,
  `view_count` INT UNSIGNED NOT NULL DEFAULT 0,
  `created_at` DATETIME(6) NOT NULL,
  `updated_at` DATETIME(6) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `products_product_title_idx` (`title`),
  KEY `products_product_status_published_idx` (`status`, `published_at`),
  KEY `products_product_category_status_idx` (`category_id`, `status`, `published_at`),
  KEY `products_product_price_status_idx` (`price`, `status`),
  KEY `products_product_seller_status_idx` (`seller_id`, `status`, `created_at`),
  KEY `products_product_transfer_defect_idx` (`transfer_count`, `defect_level_id`),
  CONSTRAINT `products_product_transfer_gte_3` CHECK (`transfer_count` >= 3),
  CONSTRAINT `products_product_price_positive` CHECK (`price` > 0),
  CONSTRAINT `products_product_original_price_positive` CHECK (`original_price` > 0),
  CONSTRAINT `products_product_seller_fk` FOREIGN KEY (`seller_id`)
    REFERENCES `accounts_user` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `products_product_category_fk` FOREIGN KEY (`category_id`)
    REFERENCES `catalog_category` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `products_product_defect_level_fk` FOREIGN KEY (`defect_level_id`)
    REFERENCES `catalog_defectlevel` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `products_product_region_fk` FOREIGN KEY (`region_id`)
    REFERENCES `catalog_region` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `products_product_defect_types` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `product_id` BIGINT NOT NULL,
  `defecttype_id` BIGINT NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `products_product_defect_type_uniq` (`product_id`, `defecttype_id`),
  CONSTRAINT `products_product_defect_type_product_fk` FOREIGN KEY (`product_id`)
    REFERENCES `products_product` (`id`) ON DELETE CASCADE,
  CONSTRAINT `products_product_defect_type_tag_fk` FOREIGN KEY (`defecttype_id`)
    REFERENCES `catalog_defecttype` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `products_product_attribute_tags` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `product_id` BIGINT NOT NULL,
  `attributetag_id` BIGINT NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `products_product_attribute_tag_uniq` (`product_id`, `attributetag_id`),
  CONSTRAINT `products_product_attribute_product_fk` FOREIGN KEY (`product_id`)
    REFERENCES `products_product` (`id`) ON DELETE CASCADE,
  CONSTRAINT `products_product_attribute_tag_fk` FOREIGN KEY (`attributetag_id`)
    REFERENCES `catalog_attributetag` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `products_productimage` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `product_id` BIGINT NOT NULL,
  `image` VARCHAR(100) NOT NULL,
  `image_type` VARCHAR(20) NOT NULL DEFAULT 'defect',
  `caption` VARCHAR(255) NOT NULL,
  `sort_order` INT UNSIGNED NOT NULL DEFAULT 0,
  `created_at` DATETIME(6) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `products_image_product_type_sort_idx` (`product_id`, `image_type`, `sort_order`),
  CONSTRAINT `products_image_product_fk` FOREIGN KEY (`product_id`)
    REFERENCES `products_product` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `products_productreview` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `product_id` BIGINT NOT NULL,
  `reviewer_id` BIGINT NOT NULL,
  `result` VARCHAR(20) NOT NULL,
  `reason` VARCHAR(500) NOT NULL,
  `created_at` DATETIME(6) NOT NULL,
  PRIMARY KEY (`id`),
  CONSTRAINT `products_review_product_fk` FOREIGN KEY (`product_id`)
    REFERENCES `products_product` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `products_review_reviewer_fk` FOREIGN KEY (`reviewer_id`)
    REFERENCES `accounts_user` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `products_favorite` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `user_id` BIGINT NOT NULL,
  `product_id` BIGINT NOT NULL,
  `created_at` DATETIME(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `products_favorite_user_product_uniq` (`user_id`, `product_id`),
  CONSTRAINT `products_favorite_user_fk` FOREIGN KEY (`user_id`)
    REFERENCES `accounts_user` (`id`) ON DELETE CASCADE,
  CONSTRAINT `products_favorite_product_fk` FOREIGN KEY (`product_id`)
    REFERENCES `products_product` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `products_productview` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `user_id` BIGINT NULL,
  `product_id` BIGINT NOT NULL,
  `session_key` VARCHAR(40) NOT NULL,
  `view_count` INT UNSIGNED NOT NULL DEFAULT 1,
  `last_viewed_at` DATETIME(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `products_view_user_product_uniq` (`user_id`, `product_id`),
  KEY `products_view_session_product_idx` (`session_key`, `product_id`),
  CONSTRAINT `products_view_user_fk` FOREIGN KEY (`user_id`)
    REFERENCES `accounts_user` (`id`) ON DELETE CASCADE,
  CONSTRAINT `products_view_product_fk` FOREIGN KEY (`product_id`)
    REFERENCES `products_product` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
