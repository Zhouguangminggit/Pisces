CREATE TABLE IF NOT EXISTS `commerce_cart` (
  `id` BIGINT NOT NULL AUTO_INCREMENT, `user_id` BIGINT NOT NULL,
  `updated_at` DATETIME(6) NOT NULL, PRIMARY KEY (`id`),
  UNIQUE KEY `commerce_cart_user_uniq` (`user_id`),
  CONSTRAINT `commerce_cart_user_fk` FOREIGN KEY (`user_id`) REFERENCES `accounts_user` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `commerce_cartitem` (
  `id` BIGINT NOT NULL AUTO_INCREMENT, `cart_id` BIGINT NOT NULL,
  `product_id` BIGINT NOT NULL, `created_at` DATETIME(6) NOT NULL,
  PRIMARY KEY (`id`), UNIQUE KEY `commerce_cart_product_uniq` (`cart_id`,`product_id`),
  CONSTRAINT `commerce_cartitem_cart_fk` FOREIGN KEY (`cart_id`) REFERENCES `commerce_cart` (`id`) ON DELETE CASCADE,
  CONSTRAINT `commerce_cartitem_product_fk` FOREIGN KEY (`product_id`) REFERENCES `products_product` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `commerce_checkoutbatch` (
  `id` BIGINT NOT NULL AUTO_INCREMENT, `number` VARCHAR(40) NOT NULL,
  `buyer_id` BIGINT NOT NULL, `status` VARCHAR(20) NOT NULL DEFAULT 'pending',
  `product_amount` DECIMAL(14,2) NOT NULL DEFAULT 0,
  `shipping_amount` DECIMAL(14,2) NOT NULL DEFAULT 0,
  `total_amount` DECIMAL(14,2) NOT NULL DEFAULT 0,
  `address_snapshot` JSON NOT NULL, `notice_version` VARCHAR(30) NOT NULL,
  `notice_content` LONGTEXT NOT NULL, `notice_confirmed_at` DATETIME(6) NOT NULL,
  `expires_at` DATETIME(6) NOT NULL, `paid_at` DATETIME(6) NULL,
  `cancelled_at` DATETIME(6) NULL, `created_at` DATETIME(6) NOT NULL,
  PRIMARY KEY (`id`), UNIQUE KEY `commerce_checkout_number_uniq` (`number`),
  KEY `commerce_checkout_status_idx` (`status`), KEY `commerce_checkout_expires_idx` (`expires_at`),
  KEY `commerce_checkout_buyer_status_idx` (`buyer_id`,`status`,`created_at`),
  CONSTRAINT `commerce_checkout_buyer_fk` FOREIGN KEY (`buyer_id`) REFERENCES `accounts_user` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `commerce_order` (
  `id` BIGINT NOT NULL AUTO_INCREMENT, `number` VARCHAR(40) NOT NULL,
  `batch_id` BIGINT NOT NULL, `buyer_id` BIGINT NOT NULL, `seller_id` BIGINT NOT NULL,
  `status` VARCHAR(30) NOT NULL DEFAULT 'pending_payment',
  `product_amount` DECIMAL(14,2) NOT NULL, `shipping_amount` DECIMAL(14,2) NOT NULL,
  `total_amount` DECIMAL(14,2) NOT NULL, `address_snapshot` JSON NOT NULL,
  `shipping_method` VARCHAR(20) NOT NULL, `expires_at` DATETIME(6) NOT NULL,
  `paid_at` DATETIME(6) NULL, `cancelled_at` DATETIME(6) NULL,
  `created_at` DATETIME(6) NOT NULL, `updated_at` DATETIME(6) NOT NULL,
  PRIMARY KEY (`id`), UNIQUE KEY `commerce_order_number_uniq` (`number`),
  KEY `commerce_order_buyer_status_idx` (`buyer_id`,`status`,`created_at`),
  KEY `commerce_order_seller_status_idx` (`seller_id`,`status`,`created_at`),
  CONSTRAINT `commerce_order_batch_fk` FOREIGN KEY (`batch_id`) REFERENCES `commerce_checkoutbatch` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `commerce_order_buyer_fk` FOREIGN KEY (`buyer_id`) REFERENCES `accounts_user` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `commerce_order_seller_fk` FOREIGN KEY (`seller_id`) REFERENCES `accounts_user` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `commerce_orderitem` (
  `id` BIGINT NOT NULL AUTO_INCREMENT, `order_id` BIGINT NOT NULL, `product_id` BIGINT NOT NULL,
  `title` VARCHAR(100) NOT NULL, `image` VARCHAR(500) NOT NULL,
  `price` DECIMAL(12,2) NOT NULL, `original_price` DECIMAL(12,2) NOT NULL,
  `transfer_count` SMALLINT UNSIGNED NOT NULL, `defect_level` VARCHAR(50) NOT NULL,
  `defect_description` LONGTEXT NOT NULL, PRIMARY KEY (`id`),
  UNIQUE KEY `commerce_order_product_uniq` (`order_id`,`product_id`),
  CONSTRAINT `commerce_orderitem_order_fk` FOREIGN KEY (`order_id`) REFERENCES `commerce_order` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `commerce_orderitem_product_fk` FOREIGN KEY (`product_id`) REFERENCES `products_product` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `commerce_orderstatuslog` (
  `id` BIGINT NOT NULL AUTO_INCREMENT, `order_id` BIGINT NOT NULL,
  `from_status` VARCHAR(30) NOT NULL, `to_status` VARCHAR(30) NOT NULL,
  `reason` VARCHAR(500) NOT NULL, `actor_id` BIGINT NULL, `created_at` DATETIME(6) NOT NULL,
  PRIMARY KEY (`id`),
  CONSTRAINT `commerce_statuslog_order_fk` FOREIGN KEY (`order_id`) REFERENCES `commerce_order` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `commerce_statuslog_actor_fk` FOREIGN KEY (`actor_id`) REFERENCES `accounts_user` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `commerce_payment` (
  `id` BIGINT NOT NULL AUTO_INCREMENT, `number` VARCHAR(40) NOT NULL,
  `batch_id` BIGINT NOT NULL, `provider` VARCHAR(30) NOT NULL,
  `status` VARCHAR(20) NOT NULL DEFAULT 'pending', `amount` DECIMAL(14,2) NOT NULL,
  `refunded_amount` DECIMAL(14,2) NOT NULL DEFAULT 0,
  `provider_transaction_id` VARCHAR(100) NULL, `created_at` DATETIME(6) NOT NULL,
  `succeeded_at` DATETIME(6) NULL, `refunded_at` DATETIME(6) NULL,
  PRIMARY KEY (`id`), UNIQUE KEY `commerce_payment_number_uniq` (`number`),
  UNIQUE KEY `commerce_payment_batch_uniq` (`batch_id`),
  UNIQUE KEY `commerce_payment_provider_txn_uniq` (`provider_transaction_id`),
  KEY `commerce_payment_status_idx` (`status`),
  CONSTRAINT `commerce_payment_batch_fk` FOREIGN KEY (`batch_id`) REFERENCES `commerce_checkoutbatch` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

ALTER TABLE `commerce_payment`
  ADD COLUMN IF NOT EXISTS `refunded_amount` DECIMAL(14,2) NOT NULL DEFAULT 0;

CREATE TABLE IF NOT EXISTS `commerce_paymentcallback` (
  `id` BIGINT NOT NULL AUTO_INCREMENT, `payment_id` BIGINT NOT NULL,
  `event_id` VARCHAR(100) NOT NULL, `payload_hash` VARCHAR(64) NOT NULL,
  `accepted` BOOLEAN NOT NULL DEFAULT FALSE, `created_at` DATETIME(6) NOT NULL,
  PRIMARY KEY (`id`), UNIQUE KEY `commerce_callback_event_uniq` (`event_id`),
  CONSTRAINT `commerce_callback_payment_fk` FOREIGN KEY (`payment_id`) REFERENCES `commerce_payment` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

ALTER TABLE `commerce_order`
  ADD COLUMN IF NOT EXISTS `auto_receive_at` DATETIME(6) NULL,
  ADD COLUMN IF NOT EXISTS `received_at` DATETIME(6) NULL,
  ADD COLUMN IF NOT EXISTS `completed_at` DATETIME(6) NULL,
  ADD COLUMN IF NOT EXISTS `stats_applied` BOOLEAN NOT NULL DEFAULT FALSE;

CREATE TABLE IF NOT EXISTS `commerce_shipment` (
  `id` BIGINT NOT NULL AUTO_INCREMENT, `order_id` BIGINT NOT NULL,
  `carrier` VARCHAR(100) NOT NULL, `tracking_number` VARCHAR(100) NOT NULL,
  `status` VARCHAR(20) NOT NULL DEFAULT 'shipped', `shipped_at` DATETIME(6) NOT NULL,
  `delivered_at` DATETIME(6) NULL, `updated_at` DATETIME(6) NOT NULL,
  PRIMARY KEY (`id`), UNIQUE KEY `commerce_shipment_order_uniq` (`order_id`),
  UNIQUE KEY `commerce_carrier_tracking_uniq` (`carrier`,`tracking_number`),
  KEY `commerce_shipment_status_idx` (`status`),
  CONSTRAINT `commerce_shipment_order_fk` FOREIGN KEY (`order_id`) REFERENCES `commerce_order` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `commerce_logisticsevent` (
  `id` BIGINT NOT NULL AUTO_INCREMENT, `shipment_id` BIGINT NOT NULL,
  `status` VARCHAR(20) NOT NULL, `description` VARCHAR(500) NOT NULL,
  `location` VARCHAR(100) NOT NULL, `occurred_at` DATETIME(6) NOT NULL,
  `created_at` DATETIME(6) NOT NULL, PRIMARY KEY (`id`),
  UNIQUE KEY `commerce_logistics_event_uniq` (`shipment_id`,`status`,`occurred_at`),
  CONSTRAINT `commerce_logistics_shipment_fk` FOREIGN KEY (`shipment_id`) REFERENCES `commerce_shipment` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `commerce_tradereview` (
  `id` BIGINT NOT NULL AUTO_INCREMENT, `order_id` BIGINT NOT NULL,
  `reviewer_id` BIGINT NOT NULL, `reviewee_id` BIGINT NOT NULL,
  `direction` VARCHAR(30) NOT NULL, `rating` SMALLINT UNSIGNED NOT NULL,
  `content` VARCHAR(1000) NOT NULL, `credit_delta` INT NOT NULL DEFAULT 0,
  `created_at` DATETIME(6) NOT NULL, PRIMARY KEY (`id`),
  UNIQUE KEY `commerce_order_reviewer_uniq` (`order_id`,`reviewer_id`),
  CONSTRAINT `commerce_review_rating_1_5` CHECK (`rating` BETWEEN 1 AND 5),
  CONSTRAINT `commerce_review_order_fk` FOREIGN KEY (`order_id`) REFERENCES `commerce_order` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `commerce_review_reviewer_fk` FOREIGN KEY (`reviewer_id`) REFERENCES `accounts_user` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `commerce_review_reviewee_fk` FOREIGN KEY (`reviewee_id`) REFERENCES `accounts_user` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
