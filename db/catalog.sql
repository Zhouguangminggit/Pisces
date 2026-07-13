CREATE TABLE IF NOT EXISTS `catalog_defectlevel` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `is_enabled` BOOLEAN NOT NULL DEFAULT TRUE,
  `sort_order` INT UNSIGNED NOT NULL DEFAULT 0,
  `created_at` DATETIME(6) NOT NULL,
  `updated_at` DATETIME(6) NOT NULL,
  `code` VARCHAR(30) NOT NULL,
  `name` VARCHAR(30) NOT NULL,
  `description` VARCHAR(255) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `catalog_defectlevel_code_uniq` (`code`),
  UNIQUE KEY `catalog_defectlevel_name_uniq` (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `catalog_defecttype` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `is_enabled` BOOLEAN NOT NULL DEFAULT TRUE,
  `sort_order` INT UNSIGNED NOT NULL DEFAULT 0,
  `created_at` DATETIME(6) NOT NULL,
  `updated_at` DATETIME(6) NOT NULL,
  `name` VARCHAR(50) NOT NULL,
  `description` VARCHAR(255) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `catalog_defecttype_name_uniq` (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `catalog_category` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `is_enabled` BOOLEAN NOT NULL DEFAULT TRUE,
  `sort_order` INT UNSIGNED NOT NULL DEFAULT 0,
  `created_at` DATETIME(6) NOT NULL,
  `updated_at` DATETIME(6) NOT NULL,
  `name` VARCHAR(50) NOT NULL,
  `slug` VARCHAR(60) NOT NULL,
  `icon` VARCHAR(100) NOT NULL,
  `description` VARCHAR(255) NOT NULL,
  `parent_id` BIGINT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `catalog_category_slug_uniq` (`slug`),
  UNIQUE KEY `catalog_category_parent_name_uniq` (`parent_id`, `name`),
  KEY `catalog_category_parent_enabled_sort_idx` (`parent_id`, `is_enabled`, `sort_order`),
  CONSTRAINT `catalog_category_parent_fk` FOREIGN KEY (`parent_id`)
    REFERENCES `catalog_category` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `catalog_attributetag` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `is_enabled` BOOLEAN NOT NULL DEFAULT TRUE,
  `sort_order` INT UNSIGNED NOT NULL DEFAULT 0,
  `created_at` DATETIME(6) NOT NULL,
  `updated_at` DATETIME(6) NOT NULL,
  `name` VARCHAR(50) NOT NULL,
  `category_id` BIGINT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `catalog_attribute_category_name_uniq` (`category_id`, `name`),
  CONSTRAINT `catalog_attribute_category_fk` FOREIGN KEY (`category_id`)
    REFERENCES `catalog_category` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `catalog_region` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `is_enabled` BOOLEAN NOT NULL DEFAULT TRUE,
  `sort_order` INT UNSIGNED NOT NULL DEFAULT 0,
  `created_at` DATETIME(6) NOT NULL,
  `updated_at` DATETIME(6) NOT NULL,
  `code` VARCHAR(20) NOT NULL,
  `name` VARCHAR(50) NOT NULL,
  `parent_id` BIGINT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `catalog_region_code_uniq` (`code`),
  KEY `catalog_region_parent_enabled_sort_idx` (`parent_id`, `is_enabled`, `sort_order`),
  CONSTRAINT `catalog_region_parent_fk` FOREIGN KEY (`parent_id`)
    REFERENCES `catalog_region` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
