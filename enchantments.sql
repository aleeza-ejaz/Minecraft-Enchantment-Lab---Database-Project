-- creating the database
DROP DATABASE IF EXISTS enchantments;
CREATE DATABASE enchantments;

-- selecting the database
USE enchantments;

-- creating tables 
CREATE TABLE enchantments (
  enchantment_id INT PRIMARY KEY, name VARCHAR(50) NOT NULL, type VARCHAR(20),
  compatibility VARCHAR(100), weight INT, obtainable BOOLEAN, max_lvl INT,
  game_edition VARCHAR(20), description TEXT, treasure BOOLEAN, curse BOOLEAN);

-- added for login: one row per account (password is stored as a salted PBKDF2 hash, never plain text)
CREATE TABLE players (
  player_id INT PRIMARY KEY AUTO_INCREMENT, username VARCHAR(30) NOT NULL UNIQUE,
  email VARCHAR(80) NOT NULL UNIQUE, password_hash VARCHAR(255) NOT NULL, joined_date DATE);

CREATE TABLE trial_items (
  item_id INT PRIMARY KEY AUTO_INCREMENT, name VARCHAR(60) NOT NULL, base VARCHAR(30),
  category VARCHAR(30), date_created DATE, date_modified DATE,
  material VARCHAR(20) NOT NULL DEFAULT 'Standard',
  player_id INT NOT NULL,
  UNIQUE KEY uq_player_build (player_id, name),
  FOREIGN KEY (player_id) REFERENCES players(player_id) ON DELETE CASCADE);

CREATE TABLE item_enchantments (
  item_enchantment_id INT PRIMARY KEY AUTO_INCREMENT, enchantment_level INT,
  item_id INT, enchantment_id INT,

  FOREIGN KEY (item_id) REFERENCES trial_items(item_id) ON DELETE CASCADE,
 
  FOREIGN KEY (enchantment_id) REFERENCES enchantments(enchantment_id));

--  Build summary formulas (data taken from the vanilla Java Edition data files) -----------
-- Enchanting-table cost of each enchantment:  minimum cost at level L = min_cost_base + min_cost_per_level * (L - 1)
CREATE TABLE enchantment_costs (
  enchantment_id INT PRIMARY KEY, min_cost_base INT NOT NULL, min_cost_per_level INT NOT NULL,
  FOREIGN KEY (enchantment_id) REFERENCES enchantments(enchantment_id) ON DELETE CASCADE);

-- Pairs that can never be on the same item (one row per pair, enchantment_a < enchantment_b)
CREATE TABLE enchantment_conflicts (
  enchantment_a INT NOT NULL, enchantment_b INT NOT NULL,
  PRIMARY KEY (enchantment_a, enchantment_b),
  CHECK (enchantment_a < enchantment_b),
  FOREIGN KEY (enchantment_a) REFERENCES enchantments(enchantment_id) ON DELETE CASCADE,
  FOREIGN KEY (enchantment_b) REFERENCES enchantments(enchantment_id) ON DELETE CASCADE);

-- Base stats per tool and material.
--   durability     = uses before the item breaks
--   attack_damage  = damage of one full-charge hit (hand 1 + item bonus); NULL = not a weapon.
--                    For Bow / Crossbow it is the arrow damage at full draw (arrow base 2 x launch speed 3.0 / 3.15).
--   enchantability = the item's enchantability (higher = better chance at the enchanting table)
CREATE TABLE item_stats (
  item_stat_id INT PRIMARY KEY AUTO_INCREMENT, tool VARCHAR(30) NOT NULL, material VARCHAR(20) NOT NULL,
  durability INT NOT NULL, attack_damage DECIMAL(4,1), enchantability INT NOT NULL,
  UNIQUE KEY uq_tool_material (tool, material));

-- updating tables  
INSERT INTO enchantments VALUES (1,'Protection','Armor','helmet;chestplate;leggings;boots',10,1,4,'Both','Reduces most damage.',0,0);
INSERT INTO enchantments VALUES (2,'Fire Protection','Armor','helmet;chestplate;leggings;boots',5,1,4,'Both','Reduces fire damage and burning time.',0,0);
INSERT INTO enchantments VALUES (3,'Feather Falling','Armor','boots',5,1,4,'Both','Reduces fall damage.',0,0);
INSERT INTO enchantments VALUES (4,'Blast Protection','Armor','helmet;chestplate;leggings;boots',2,1,4,'Both','Reduces explosion damage and knockback.',0,0);
INSERT INTO enchantments VALUES (5,'Projectile Protection','Armor','helmet;chestplate;leggings;boots',5,1,4,'Both','Reduces projectile damage.',0,0);
INSERT INTO enchantments VALUES (6,'Thorns','Armor','helmet;chestplate;leggings;boots',1,1,3,'Both','Reflects damage back to attackers.',0,0);
INSERT INTO enchantments VALUES (7,'Respiration','Armor','helmet',2,1,3,'Both','Extends underwater breathing time.',0,0);
INSERT INTO enchantments VALUES (8,'Aqua Affinity','Armor','helmet',2,1,1,'Both','Removes the underwater mining penalty.',0,0);
INSERT INTO enchantments VALUES (9,'Depth Strider','Armor','boots',2,1,3,'Both','Increases movement speed underwater.',0,0);
INSERT INTO enchantments VALUES (10,'Frost Walker','Armor','boots',2,0,2,'Both','Freezes water into ice underfoot.',1,0);
INSERT INTO enchantments VALUES (11,'Soul Speed','Armor','boots',1,0,3,'Both','Faster movement on soul sand and soul soil.',1,0);
INSERT INTO enchantments VALUES (12,'Swift Sneak','Armor','leggings',1,0,3,'Both','Faster movement while sneaking.',1,0);
INSERT INTO enchantments VALUES (13,'Curse of Binding','Armor','helmet;chestplate;leggings;boots',1,0,1,'Both','Item cannot be removed once equipped.',1,1);
INSERT INTO enchantments VALUES (14,'Sharpness','Weapon','sword;axe;spear',10,1,5,'Both','Increases melee damage.',0,0);
INSERT INTO enchantments VALUES (15,'Smite','Weapon','sword;axe;spear',5,1,5,'Both','Extra damage to undead mobs.',0,0);
INSERT INTO enchantments VALUES (16,'Bane of Arthropods','Weapon','sword;axe;spear',5,1,5,'Both','Extra damage to arthropods and slows them.',0,0);
INSERT INTO enchantments VALUES (17,'Knockback','Weapon','sword;spear',5,1,2,'Both','Pushes targets back.',0,0);
INSERT INTO enchantments VALUES (18,'Fire Aspect','Weapon','sword;spear',2,1,2,'Both','Sets targets on fire.',0,0);
INSERT INTO enchantments VALUES (19,'Looting','Weapon','sword;spear',2,1,3,'Both','Increases mob loot drops.',0,0);
INSERT INTO enchantments VALUES (20,'Sweeping Edge','Weapon','sword',2,1,3,'Java','Increases sweep attack damage.',0,0);
INSERT INTO enchantments VALUES (21,'Density','Weapon','mace',5,1,5,'Both','Extra smash damage per block fallen.',0,0);
INSERT INTO enchantments VALUES (22,'Breach','Weapon','mace',2,1,4,'Both','Reduces the effectiveness of target armor.',0,0);
INSERT INTO enchantments VALUES (23,'Wind Burst','Weapon','mace',2,0,3,'Both','Launches the wielder upward after a smash attack.',1,0);
INSERT INTO enchantments VALUES (24,'Power','Bow','bow',10,1,5,'Both','Increases arrow damage.',0,0);
INSERT INTO enchantments VALUES (25,'Punch','Bow','bow',2,1,2,'Both','Increases arrow knockback.',0,0);
INSERT INTO enchantments VALUES (26,'Flame','Bow','bow',2,1,1,'Both','Arrows set targets on fire.',0,0);
INSERT INTO enchantments VALUES (27,'Infinity','Bow','bow',1,1,1,'Both','Shoots without consuming arrows.',0,0);
INSERT INTO enchantments VALUES (28,'Multishot','Crossbow','crossbow',2,1,1,'Both','Fires three arrows at once.',0,0);
INSERT INTO enchantments VALUES (29,'Piercing','Crossbow','crossbow',10,1,4,'Both','Arrows pass through multiple entities.',0,0);
INSERT INTO enchantments VALUES (30,'Quick Charge','Crossbow','crossbow',5,1,3,'Both','Reduces reload time.',0,0);
INSERT INTO enchantments VALUES (31,'Loyalty','Trident','trident',5,1,3,'Both','Trident returns after being thrown.',0,0);
INSERT INTO enchantments VALUES (32,'Impaling','Trident','trident',2,1,5,'Both','Extra damage to aquatic mobs (Bedrock: all wet mobs).',0,0);
INSERT INTO enchantments VALUES (33,'Riptide','Trident','trident',2,1,3,'Both','Launches the player through water or rain.',0,0);
INSERT INTO enchantments VALUES (34,'Channeling','Trident','trident',1,1,1,'Both','Summons lightning during thunderstorms.',0,0);
INSERT INTO enchantments VALUES (35,'Efficiency','Tool','pickaxe;shovel;axe;hoe',10,1,5,'Both','Increases mining speed.',0,0);
INSERT INTO enchantments VALUES (36,'Silk Touch','Tool','pickaxe;shovel;axe;hoe',1,1,1,'Both','Blocks drop themselves.',0,0);
INSERT INTO enchantments VALUES (37,'Fortune','Tool','pickaxe;shovel;axe;hoe',2,1,3,'Both','Increases block drops.',0,0);
INSERT INTO enchantments VALUES (38,'Luck of the Sea','Fishing','fishing rod',2,1,3,'Both','Improves fishing loot.',0,0);
INSERT INTO enchantments VALUES (39,'Lure','Fishing','fishing rod',2,1,3,'Both','Fish bite faster.',0,0);
INSERT INTO enchantments VALUES (40,'Unbreaking','Universal','all durable items',5,1,3,'Both','Chance to avoid durability loss.',0,0);
INSERT INTO enchantments VALUES (41,'Mending','Universal','all durable items',2,0,1,'Both','Repairs the item using XP.',1,0);
INSERT INTO enchantments VALUES (42,'Curse of Vanishing','Universal','all durable items',1,0,1,'Both','Item disappears on death.',1,1);
INSERT INTO enchantments VALUES (43,'Lunge','Weapon','spear',5,1,3,'Both','Spear jabs launch the wielder forward in a burst of speed, using up hunger and saturation.',0,0);

-- build summary data ---------------------------------------------------------------------
INSERT INTO enchantment_costs VALUES
(1,1,11),
(2,10,8),
(3,5,6),
(4,5,8),
(5,3,6),
(6,10,20),
(7,10,10),
(8,1,0),
(9,10,10),
(10,10,10),
(11,10,10),
(12,25,25),
(13,25,0),
(14,1,11),
(15,5,8),
(16,5,8),
(17,5,20),
(18,10,20),
(19,15,9),
(20,5,9),
(21,5,8),
(22,15,9),
(23,15,9),
(24,1,10),
(25,12,20),
(26,20,0),
(27,20,0),
(28,20,0),
(29,1,10),
(30,12,20),
(31,12,7),
(32,1,8),
(33,17,7),
(34,25,0),
(35,1,10),
(36,15,0),
(37,15,9),
(38,15,9),
(39,15,9),
(40,5,8),
(41,25,25),
(42,25,0),
(43,5,8);

INSERT INTO enchantment_conflicts VALUES
(1,2),
(1,4),
(1,5),
(2,4),
(2,5),
(4,5),
(9,10),
(14,15),
(14,16),
(14,21),
(14,22),
(14,32),
(15,16),
(15,21),
(15,22),
(15,32),
(16,21),
(16,22),
(16,32),
(21,22),
(21,32),
(22,32),
(27,41),
(28,29),
(31,33),
(33,34),
(36,37);

INSERT INTO item_stats (tool, material, durability, attack_damage, enchantability) VALUES
('Sword','Wooden',59,4.0,15),
('Sword','Stone',131,5.0,5),
('Sword','Copper',190,5.0,13),
('Sword','Golden',32,4.0,22),
('Sword','Iron',250,6.0,14),
('Sword','Diamond',1561,7.0,10),
('Sword','Netherite',2031,8.0,15),
('Axe','Wooden',59,7.0,15),
('Axe','Stone',131,9.0,5),
('Axe','Copper',190,9.0,13),
('Axe','Golden',32,7.0,22),
('Axe','Iron',250,9.0,14),
('Axe','Diamond',1561,9.0,10),
('Axe','Netherite',2031,10.0,15),
('Spear','Wooden',59,1.0,15),
('Spear','Stone',131,2.0,5),
('Spear','Copper',190,2.0,13),
('Spear','Golden',32,1.0,22),
('Spear','Iron',250,3.0,14),
('Spear','Diamond',1561,4.0,10),
('Spear','Netherite',2031,5.0,15),
('Pickaxe','Wooden',59,2.0,15),
('Pickaxe','Stone',131,3.0,5),
('Pickaxe','Copper',190,3.0,13),
('Pickaxe','Golden',32,2.0,22),
('Pickaxe','Iron',250,4.0,14),
('Pickaxe','Diamond',1561,5.0,10),
('Pickaxe','Netherite',2031,6.0,15),
('Shovel','Wooden',59,2.5,15),
('Shovel','Stone',131,3.5,5),
('Shovel','Copper',190,3.5,13),
('Shovel','Golden',32,2.5,22),
('Shovel','Iron',250,4.5,14),
('Shovel','Diamond',1561,5.5,10),
('Shovel','Netherite',2031,6.5,15),
('Hoe','Wooden',59,1.0,15),
('Hoe','Stone',131,1.0,5),
('Hoe','Copper',190,1.0,13),
('Hoe','Golden',32,1.0,22),
('Hoe','Iron',250,1.0,14),
('Hoe','Diamond',1561,1.0,10),
('Hoe','Netherite',2031,1.0,15),
('Helmet','Leather',55,NULL,15),
('Helmet','Copper',121,NULL,8),
('Helmet','Chainmail',165,NULL,12),
('Helmet','Golden',77,NULL,25),
('Helmet','Iron',165,NULL,9),
('Helmet','Diamond',363,NULL,10),
('Helmet','Netherite',407,NULL,15),
('Chestplate','Leather',80,NULL,15),
('Chestplate','Copper',176,NULL,8),
('Chestplate','Chainmail',240,NULL,12),
('Chestplate','Golden',112,NULL,25),
('Chestplate','Iron',240,NULL,9),
('Chestplate','Diamond',528,NULL,10),
('Chestplate','Netherite',592,NULL,15),
('Leggings','Leather',75,NULL,15),
('Leggings','Copper',165,NULL,8),
('Leggings','Chainmail',225,NULL,12),
('Leggings','Golden',105,NULL,25),
('Leggings','Iron',225,NULL,9),
('Leggings','Diamond',495,NULL,10),
('Leggings','Netherite',555,NULL,15),
('Boots','Leather',65,NULL,15),
('Boots','Copper',143,NULL,8),
('Boots','Chainmail',195,NULL,12),
('Boots','Golden',91,NULL,25),
('Boots','Iron',195,NULL,9),
('Boots','Diamond',429,NULL,10),
('Boots','Netherite',481,NULL,15),
('Helmet','Turtle',275,NULL,9),
('Mace','Standard',500,6.0,15),
('Bow','Standard',384,6.0,1),
('Crossbow','Standard',465,6.3,1),
('Trident','Standard',250,9.0,1),
('Fishing Rod','Standard',64,NULL,1);