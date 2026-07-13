CREATE TABLE IF NOT EXISTS `after_sales_refundrequest` (
  `id` BIGINT NOT NULL AUTO_INCREMENT, `number` VARCHAR(40) NOT NULL,
  `order_id` BIGINT NOT NULL, `buyer_id` BIGINT NOT NULL, `seller_id` BIGINT NOT NULL,
  `status` VARCHAR(30) NOT NULL DEFAULT 'pending_seller',
  `previous_order_status` VARCHAR(30) NOT NULL, `reason` VARCHAR(1000) NOT NULL,
  `refund_amount` DECIMAL(14,2) NOT NULL, `seller_response` VARCHAR(1000) NOT NULL,
  `platform_decision` VARCHAR(1000) NOT NULL, `applied_at` DATETIME(6) NOT NULL,
  `seller_processed_at` DATETIME(6) NULL, `platform_processed_at` DATETIME(6) NULL,
  `completed_at` DATETIME(6) NULL, `stats_reversed` BOOLEAN NOT NULL DEFAULT FALSE,
  PRIMARY KEY (`id`), UNIQUE KEY `after_sales_refund_number_uniq` (`number`),
  UNIQUE KEY `after_sales_refund_order_uniq` (`order_id`),
  KEY `after_sales_status_applied_idx` (`status`,`applied_at`),
  KEY `after_sales_seller_status_idx` (`seller_id`,`status`,`applied_at`),
  CONSTRAINT `after_sales_refund_order_fk` FOREIGN KEY (`order_id`) REFERENCES `commerce_order` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `after_sales_refund_buyer_fk` FOREIGN KEY (`buyer_id`) REFERENCES `accounts_user` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `after_sales_refund_seller_fk` FOREIGN KEY (`seller_id`) REFERENCES `accounts_user` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `after_sales_refundevidence` (
  `id` BIGINT NOT NULL AUTO_INCREMENT, `refund_request_id` BIGINT NOT NULL,
  `file` VARCHAR(100) NOT NULL, `description` VARCHAR(255) NOT NULL,
  `created_at` DATETIME(6) NOT NULL, PRIMARY KEY (`id`),
  CONSTRAINT `after_sales_evidence_refund_fk` FOREIGN KEY (`refund_request_id`) REFERENCES `after_sales_refundrequest` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `after_sales_appeal` (
  `id` BIGINT NOT NULL AUTO_INCREMENT, `refund_request_id` BIGINT NOT NULL,
  `applicant_id` BIGINT NOT NULL, `reason` VARCHAR(1000) NOT NULL,
  `created_at` DATETIME(6) NOT NULL, PRIMARY KEY (`id`),
  UNIQUE KEY `after_sales_appeal_refund_uniq` (`refund_request_id`),
  CONSTRAINT `after_sales_appeal_refund_fk` FOREIGN KEY (`refund_request_id`) REFERENCES `after_sales_refundrequest` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `after_sales_appeal_user_fk` FOREIGN KEY (`applicant_id`) REFERENCES `accounts_user` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `after_sales_refundtransaction` (
  `id` BIGINT NOT NULL AUTO_INCREMENT, `refund_request_id` BIGINT NOT NULL,
  `payment_id` BIGINT NOT NULL, `amount` DECIMAL(14,2) NOT NULL,
  `provider_refund_id` VARCHAR(100) NOT NULL, `status` VARCHAR(20) NOT NULL,
  `created_at` DATETIME(6) NOT NULL, PRIMARY KEY (`id`),
  UNIQUE KEY `after_sales_transaction_refund_uniq` (`refund_request_id`),
  UNIQUE KEY `after_sales_provider_refund_uniq` (`provider_refund_id`),
  CONSTRAINT `after_sales_transaction_refund_fk` FOREIGN KEY (`refund_request_id`) REFERENCES `after_sales_refundrequest` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `after_sales_transaction_payment_fk` FOREIGN KEY (`payment_id`) REFERENCES `commerce_payment` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `after_sales_aftersalelog` (
  `id` BIGINT NOT NULL AUTO_INCREMENT, `refund_request_id` BIGINT NOT NULL,
  `from_status` VARCHAR(30) NOT NULL, `to_status` VARCHAR(30) NOT NULL,
  `action` VARCHAR(100) NOT NULL, `note` VARCHAR(1000) NOT NULL,
  `actor_id` BIGINT NULL, `created_at` DATETIME(6) NOT NULL, PRIMARY KEY (`id`),
  CONSTRAINT `after_sales_log_refund_fk` FOREIGN KEY (`refund_request_id`) REFERENCES `after_sales_refundrequest` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `after_sales_log_actor_fk` FOREIGN KEY (`actor_id`) REFERENCES `accounts_user` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
