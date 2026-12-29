-- MySQL dump 10.13  Distrib 8.0.28, for Win64 (x86_64)
--
-- Host: 127.0.0.1    Database: shiqu_zhixuan
-- ------------------------------------------------------
-- Server version	8.0.28

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Current Database: `shiqu_zhixuan`
--

CREATE DATABASE /*!32312 IF NOT EXISTS*/ `shiqu_zhixuan` /*!40100 DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci */ /*!80016 DEFAULT ENCRYPTION='N' */;

USE `shiqu_zhixuan`;

--
-- Table structure for table `categories`
--

DROP TABLE IF EXISTS `categories`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `categories` (
  `id` int unsigned NOT NULL AUTO_INCREMENT COMMENT '分类ID',
  `name` varchar(30) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '分类名称',
  `icon` varchar(8) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '' COMMENT '分类图标（emoji）',
  `sort_order` int NOT NULL DEFAULT '0' COMMENT '排序值，越小越靠前',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_categories_name` (`name`)
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='菜品分类表';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `categories`
--

LOCK TABLES `categories` WRITE;
/*!40000 ALTER TABLE `categories` DISABLE KEYS */;
INSERT INTO `categories` VALUES (1,'能量碗','🍱',1,'2026-12-29 10:14:23'),(2,'轻食沙拉','🥗',2,'2026-12-29 10:14:23'),(3,'手作三明治','🥪',3,'2026-12-29 10:14:23'),(4,'鲜萃果饮','🍹',4,'2026-12-29 10:14:23');
/*!40000 ALTER TABLE `categories` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `dishes`
--

DROP TABLE IF EXISTS `dishes`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `dishes` (
  `id` int unsigned NOT NULL AUTO_INCREMENT COMMENT '菜品ID',
  `category_id` int unsigned NOT NULL COMMENT '所属分类ID',
  `name` varchar(60) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '菜品名称',
  `description` varchar(200) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '' COMMENT '菜品描述',
  `price` decimal(8,2) NOT NULL COMMENT '单价（元）',
  `kcal` int unsigned NOT NULL DEFAULT '0' COMMENT '热量（千卡）',
  `tags` varchar(60) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '' COMMENT '标签，逗号分隔，如 高蛋白,低脂',
  `emoji` varchar(8) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '?' COMMENT '展示图标（emoji）',
  `stock` int NOT NULL DEFAULT '0' COMMENT '剩余库存（份）',
  `sales` int unsigned NOT NULL DEFAULT '0' COMMENT '累计销量（份）',
  `is_recommend` tinyint(1) NOT NULL DEFAULT '0' COMMENT '是否今日推荐：1 是 0 否',
  `status` tinyint(1) NOT NULL DEFAULT '1' COMMENT '状态：1 上架 0 下架',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`),
  KEY `idx_dishes_category` (`category_id`),
  KEY `idx_dishes_status` (`status`),
  KEY `idx_dishes_recommend` (`is_recommend`),
  CONSTRAINT `fk_dishes_category` FOREIGN KEY (`category_id`) REFERENCES `categories` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=17 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='菜品表';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `dishes`
--

LOCK TABLES `dishes` WRITE;
/*!40000 ALTER TABLE `dishes` DISABLE KEYS */;
INSERT INTO `dishes` VALUES (1,1,'照烧鸡胸能量碗','嫩烤鸡胸、糙米、溏心蛋与时令蔬菜，照烧汁单独分装',26.00,420,'高蛋白,低脂','🍱',36,132,1,1,'2026-12-29 10:14:23'),(2,1,'三文鱼牛油果碗','低温三文鱼、牛油果、藜麦与羽衣甘蓝，搭配柚子醋汁',38.00,480,'优质脂肪,高蛋白','🥗',25,86,1,1,'2026-12-29 10:14:23'),(3,1,'牛肉藜麦能量碗','黑椒牛肉粒、三色藜麦、玉米粒与西兰花，饱腹感强',32.00,510,'增肌,高蛋白','🥩',30,74,0,1,'2026-12-29 10:14:23'),(4,1,'素食豆腐能量碗','香煎嫩豆腐、糙米、海苔碎与烤南瓜，纯素友好',22.00,360,'素食,低脂','🥘',35,52,0,1,'2026-12-29 10:14:23'),(5,2,'凯撒鸡胸沙拉','罗马生菜、烤鸡胸、帕玛森芝士碎，配低脂凯撒酱',24.00,310,'低卡,高蛋白','🥬',40,110,1,1,'2026-12-29 10:14:23'),(6,2,'金枪鱼玉米沙拉','金枪鱼、甜玉米、小番茄与紫甘蓝，油醋汁',26.00,350,'高蛋白','🥗',30,63,0,1,'2026-12-29 10:14:23'),(7,2,'田园时蔬沙拉','生菜、黄瓜、圣女果、藜麦与鹰嘴豆，清爽低卡',16.00,180,'素食,低卡','🥙',50,45,0,1,'2026-12-29 10:14:23'),(8,2,'牛油果虾仁沙拉','白灼虾仁、牛油果、混合生菜与坚果碎，柠檬油醋汁',34.00,390,'优质脂肪','🥑',20,58,0,1,'2026-12-29 10:14:23'),(9,3,'全麦鸡排三明治','全麦吐司夹香煎鸡排、生菜与番茄，少油少盐',18.00,380,'全麦,饱腹','🥪',45,95,1,1,'2026-12-29 10:14:23'),(10,3,'金枪鱼鸡蛋三明治','金枪鱼沙拉配水煮蛋与生菜，全麦吐司现做',20.00,410,'高蛋白','🥪',35,61,0,1,'2026-12-29 10:14:23'),(11,3,'牛油果滑蛋三明治','牛油果泥、嫩滑蛋与黑胡椒，口感绵密',22.00,430,'素食友好','🥑',25,49,0,1,'2026-12-29 10:14:23'),(12,3,'烟熏鸭胸三明治','烟熏鸭胸、紫甘蓝与蜂蜜芥末酱，咸香不腻',24.00,450,'高蛋白','🥪',20,37,0,1,'2026-12-29 10:14:23'),(13,4,'鲜榨橙汁','当日鲜榨，不加糖不加水，富含维生素 C',12.00,110,'维C,无添加','🍊',58,144,1,1,'2026-12-29 10:14:23'),(14,4,'羽衣甘蓝青汁','羽衣甘蓝、苹果与柠檬冷压榨取，膳食纤维丰富',15.00,90,'低卡,纤维','🥬',40,55,0,1,'2026-12-29 10:14:23'),(15,4,'冷萃美式','深烘豆冷萃 12 小时，0 糖 0 脂，提神首选',12.00,5,'0糖,提神','☕',80,160,0,1,'2026-12-29 10:14:23'),(16,4,'牛油果奶昔','牛油果、香蕉与低脂牛奶现打，代餐饱腹',18.00,260,'饱腹','🥑',30,48,0,1,'2026-12-29 10:14:23');
/*!40000 ALTER TABLE `dishes` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `order_items`
--

DROP TABLE IF EXISTS `order_items`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `order_items` (
  `id` bigint unsigned NOT NULL AUTO_INCREMENT COMMENT '明细ID',
  `order_id` bigint unsigned NOT NULL COMMENT '订单ID',
  `dish_id` int unsigned NOT NULL COMMENT '菜品ID',
  `dish_name` varchar(60) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '下单时菜名快照',
  `emoji` varchar(8) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '' COMMENT '下单时图标快照',
  `unit_price` decimal(8,2) NOT NULL COMMENT '下单时单价快照',
  `quantity` int unsigned NOT NULL COMMENT '购买份数',
  `subtotal` decimal(10,2) NOT NULL COMMENT '小计 = 单价 × 份数',
  PRIMARY KEY (`id`),
  KEY `idx_items_order` (`order_id`),
  KEY `idx_items_dish` (`dish_id`),
  CONSTRAINT `fk_items_dish` FOREIGN KEY (`dish_id`) REFERENCES `dishes` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `fk_items_order` FOREIGN KEY (`order_id`) REFERENCES `orders` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=104 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='订单明细表';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `order_items`
--

LOCK TABLES `order_items` WRITE;
/*!40000 ALTER TABLE `order_items` DISABLE KEYS */;
INSERT INTO `order_items` VALUES (1,1,5,'凯撒鸡胸沙拉','🥬',24.00,1,24.00),(2,1,13,'鲜榨橙汁','🍊',12.00,1,12.00),(3,2,1,'照烧鸡胸能量碗','🍱',26.00,1,26.00),(4,2,15,'冷萃美式','☕',12.00,1,12.00),(5,3,8,'牛油果虾仁沙拉','🥑',34.00,1,34.00),(6,3,14,'羽衣甘蓝青汁','🥬',15.00,1,15.00),(7,4,12,'烟熏鸭胸三明治','🥪',24.00,1,24.00),(8,5,9,'全麦鸡排三明治','🥪',18.00,2,36.00),(9,5,15,'冷萃美式','☕',12.00,1,12.00),(10,6,2,'三文鱼牛油果碗','🥗',38.00,1,38.00),(11,6,16,'牛油果奶昔','🥑',18.00,1,18.00),(100,100,1,'照烧鸡胸能量碗','🍱',26.00,2,52.00),(101,100,13,'鲜榨橙汁','🍊',12.00,1,12.00),(102,101,1,'照烧鸡胸能量碗','🍱',26.00,2,52.00),(103,101,13,'鲜榨橙汁','🍊',12.00,1,12.00);
/*!40000 ALTER TABLE `order_items` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `orders`
--

DROP TABLE IF EXISTS `orders`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `orders` (
  `id` bigint unsigned NOT NULL AUTO_INCREMENT COMMENT '订单ID',
  `order_no` varchar(24) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '订单编号，形如 SQ20261228113000123',
  `user_id` int unsigned NOT NULL COMMENT '下单用户ID',
  `total_amount` decimal(10,2) NOT NULL DEFAULT '0.00' COMMENT '订单总金额（元）',
  `total_count` int unsigned NOT NULL DEFAULT '0' COMMENT '菜品总份数',
  `pickup_type` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '自提' COMMENT '取餐方式：自提 / 堂食',
  `remark` varchar(200) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '' COMMENT '订单备注',
  `status` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '待取餐' COMMENT '订单状态：待取餐 / 已完成 / 已取消',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '下单时间',
  `finished_at` datetime DEFAULT NULL COMMENT '取餐完成时间',
  `cancelled_at` datetime DEFAULT NULL COMMENT '取消时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_orders_order_no` (`order_no`),
  KEY `idx_orders_user` (`user_id`),
  KEY `idx_orders_status` (`status`),
  KEY `idx_orders_created` (`created_at`),
  CONSTRAINT `fk_orders_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=102 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='订单表';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `orders`
--

LOCK TABLES `orders` WRITE;
/*!40000 ALTER TABLE `orders` DISABLE KEYS */;
INSERT INTO `orders` VALUES (1,'SQ20261228114200101',1,36.00,2,'自提','少冰，谢谢','待取餐','2026-12-28 11:42:00',NULL,NULL),(2,'SQ20261228120530202',2,38.00,2,'堂食','','已完成','2026-12-28 12:05:30','2026-12-28 12:20:00',NULL),(3,'SQ20261227182000303',3,49.00,2,'自提','不要香菜','已完成','2026-12-27 18:20:00','2026-12-27 18:35:00',NULL),(4,'SQ20261227121000404',1,24.00,1,'自提','','已取消','2026-12-27 12:10:00',NULL,'2026-12-27 12:12:00'),(5,'SQ20261226090500505',2,48.00,3,'自提','三明治加热','已完成','2026-12-26 09:05:00','2026-12-26 09:12:00',NULL),(6,'SQ20261226193000606',3,56.00,2,'堂食','','已完成','2026-12-26 19:30:00','2026-12-26 19:52:00',NULL),(100,'SQ20261229101439615',1,64.00,3,'自提','少冰，谢谢','已完成','2026-12-29 10:14:39','2026-12-29 10:14:41',NULL),(101,'SQ20261229101451978',1,64.00,3,'自提','少冰，谢谢','已完成','2026-12-29 10:14:51','2026-12-29 10:14:52',NULL);
/*!40000 ALTER TABLE `orders` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `users`
--

DROP TABLE IF EXISTS `users`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `users` (
  `id` int unsigned NOT NULL AUTO_INCREMENT COMMENT '用户ID',
  `username` varchar(30) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '登录名',
  `password_hash` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT 'PBKDF2 密码哈希',
  `nickname` varchar(30) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '昵称',
  `phone` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT '手机号（虚构测试数据）',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '注册时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_users_username` (`username`)
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户表';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `users`
--

LOCK TABLES `users` WRITE;
/*!40000 ALTER TABLE `users` DISABLE KEYS */;
INSERT INTO `users` VALUES (1,'xiaolan','pbkdf2:sha256:1000000$wc4fMa7KOF4a$5126524280be22a79c02464047c09582e58b94d4d8ca102fdc380d970cf08a72','小蓝','13800000001','2026-12-20 09:00:00'),(2,'xiaqing','pbkdf2:sha256:1000000$dhkkfF7n8fl2$b273f9cdd240c460ad8f7bb5b5f0704d6e03c824fe858ec9d2da88f4a5e60c72','小晴','13800000002','2026-12-20 09:05:00'),(3,'xiahe','pbkdf2:sha256:1000000$UXVWDSqhKxfR$484e83dfaadb2f9b34bed1ead902e1d270945228b5450ce00f9b993edd545ab3','小禾','13800000003','2026-12-20 09:10:00');
/*!40000 ALTER TABLE `users` ENABLE KEYS */;
UNLOCK TABLES;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-12-29 10:16:28
