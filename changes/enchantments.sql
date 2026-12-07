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

-- =====================================================================
-- DUMMY DATA: players (20 rows)
-- =====================================================================
INSERT INTO players (username, email, password_hash, joined_date) VALUES
('alex_mc',       'alex.mc@example.com',       'pbkdf2:sha256:600000$s01$9f86d081884c7d659a2feaa0c55ad015', '2026-01-12'),
('steve_builder', 'steve.b@example.com',       'pbkdf2:sha256:600000$s02$4b227777d4dd1fc61c6f884f48641d02', '2026-01-19'),
('nether_knight', 'nether.k@example.com',      'pbkdf2:sha256:600000$s03$ef2d127de37b942baad06145e54b0c61', '2026-02-03'),
('redstone_wiz',  'redstone.w@example.com',    'pbkdf2:sha256:600000$s04$e7f6c011776e8db7cd330b54174fd76f', '2026-02-14'),
('creeper_hunter','creeper.h@example.com',     'pbkdf2:sha256:600000$s05$7902699be42c8a8e46fbbb4501726517', '2026-02-22'),
('ender_scout',   'ender.s@example.com',       'pbkdf2:sha256:600000$s06$2c624232cdd221771294dfbb310aca00', '2026-03-05'),
('diamond_miner', 'diamond.m@example.com',     'pbkdf2:sha256:600000$s07$19581e27de7ced00ff1ce50b2047e7a5', '2026-03-18'),
('ocean_raider',  'ocean.r@example.com',       'pbkdf2:sha256:600000$s08$4a44dc15364204a80fe80e9039455cc1', '2026-04-01'),
('sky_archer',    'sky.a@example.com',         'pbkdf2:sha256:600000$s09$4fc82b26aecb47d2868c4efbe3581732', '2026-04-15'),
('mace_master',   'mace.m@example.com',        'pbkdf2:sha256:600000$s10$6b51d431df5d7f141cbececcf79edf3d', '2026-05-02'),
('villager_trade','villager.t@example.com',    'pbkdf2:sha256:600000$s11$3fdba35f04dc8c462986c992bcf87554', '2026-05-19'),
('deep_dark_pro', 'deepdark.p@example.com',    'pbkdf2:sha256:600000$s12$8527a891e224136950ff32ca212b45bc', '2026-06-08'),
('frost_walker99','frost.w@example.com',       'pbkdf2:sha256:600000$s13$e629fa6598d732768f7c726b4b621285', '2026-06-21'),
('blaze_slayer',  'blaze.s@example.com',       'pbkdf2:sha256:600000$s14$b17ef6d19c7a5b1ee83b907c595526df', '2026-07-04'),
('wither_tank',   'wither.t@example.com',      'pbkdf2:sha256:600000$s15$4523540f1504cd17100c4835e85b7e89', '2026-07-17'),
('elytra_pilot',  'elytra.p@example.com',      'pbkdf2:sha256:600000$s16$4e07408562bedb8b60ce05c1decfe3ad', '2026-08-03'),
('spear_lancer',  'spear.l@example.com',       'pbkdf2:sha256:600000$s17$d4735e3a265e16eee03f59718b9b5d03', '2026-08-29'),
('cozy_angler',   'cozy.a@example.com',        'pbkdf2:sha256:600000$s18$6b86b273ff34fce19d6b804eff5a3f57', '2026-09-10'),
('iron_golem_fan','iron.g@example.com',        'pbkdf2:sha256:600000$s19$5feceb66ffc86f38d952786c6d696c79', '2026-09-25'),
('trial_runner',  'trial.r@example.com',       'pbkdf2:sha256:600000$s20$f5ca38f748a1d6eaf726b8a42fb575c3', '2026-10-08');

-- =====================================================================
-- DUMMY DATA: trial_items (20 rows)
-- =====================================================================
INSERT INTO trial_items (name, base, category, date_created, date_modified, material, player_id) VALUES
('God Sword',            'Sword',       'Weapon',  '2026-10-01', '2026-10-05', 'Netherite', 1),
('Undead Cleaver',       'Axe',         'Weapon',  '2026-10-02', '2026-10-02', 'Netherite', 2),
('Fortune Stripper',     'Pickaxe',     'Tool',    '2026-10-03', '2026-10-06', 'Netherite', 3),
('Silk Glass Miner',     'Pickaxe',     'Tool',    '2026-10-04', '2026-10-04', 'Diamond',   4),
('Terraform Shovel',     'Shovel',      'Tool',    '2026-10-05', '2026-10-07', 'Netherite', 5),
('Harvest Hoe',          'Hoe',         'Tool',    '2026-10-06', '2026-10-06', 'Diamond',   6),
('Sniper Bow',           'Bow',         'Bow',     '2026-10-07', '2026-10-09', 'Standard',  7),
('Shotgun Crossbow',     'Crossbow',    'Crossbow','2026-10-08', '2026-10-08', 'Standard',  8),
('Piercing Crossbow',    'Crossbow',    'Crossbow','2026-10-09', '2026-10-10', 'Standard',  9),
('Storm Trident',        'Trident',     'Trident', '2026-10-10', '2026-10-12', 'Standard',  10),
('Riptide Launcher',     'Trident',     'Trident', '2026-10-11', '2026-10-11', 'Standard',  11),
('Skyfall Mace',         'Mace',        'Weapon',  '2026-10-12', '2026-10-14', 'Standard',  12),
('Ocean Diver Helm',     'Helmet',      'Armor',   '2026-10-13', '2026-10-13', 'Turtle',    13),
('Nether Tank Chest',    'Chestplate',  'Armor',   '2026-10-14', '2026-10-15', 'Netherite', 14),
('Deep Dark Pants',      'Leggings',    'Armor',   '2026-10-15', '2026-10-15', 'Netherite', 15),
('Feather Striders',     'Boots',       'Armor',   '2026-10-16', '2026-10-18', 'Netherite', 16),
('Lunge Spear',          'Spear',       'Weapon',  '2026-10-17', '2026-10-17', 'Diamond',   17),
('Treasure Rod',         'Fishing Rod', 'Fishing', '2026-10-18', '2026-10-19', 'Standard',  18),
('Starter Iron Blade',   'Sword',       'Weapon',  '2026-10-19', '2026-10-19', 'Iron',      19),
('Trial Chamber Boots',  'Boots',       'Armor',   '2026-10-20', '2026-10-21', 'Diamond',   20);

-- =====================================================================
-- DUMMY DATA: item_enchantments (40 rows)
-- =====================================================================
INSERT INTO item_enchantments (enchantment_level, item_id, enchantment_id) VALUES
-- 1. God Sword (Sharpness V, Looting III, Sweeping Edge III, Unbreaking III, Mending)
(5, 1, 14), (3, 1, 19), (3, 1, 20), (3, 1, 40), (1, 1, 41),
-- 2. Undead Cleaver (Smite V, Efficiency V, Unbreaking III)
(5, 2, 15), (5, 2, 35), (3, 2, 40),
-- 3. Fortune Stripper (Efficiency V, Fortune III, Unbreaking III, Mending)
(5, 3, 35), (3, 3, 37), (3, 3, 40), (1, 3, 41),
-- 4. Silk Glass Miner (Efficiency V, Silk Touch I, Unbreaking III)
(5, 4, 35), (1, 4, 36), (3, 4, 40),
-- 5. Terraform Shovel (Efficiency V, Unbreaking III)
(5, 5, 35), (3, 5, 40),
-- 6. Harvest Hoe (Fortune III, Mending)
(3, 6, 37), (1, 6, 41),
-- 7. Sniper Bow (Power V, Flame I, Infinity I)
(5, 7, 24), (1, 7, 26), (1, 7, 27),
-- 8. Shotgun Crossbow (Multishot I, Quick Charge III)
(1, 8, 28), (3, 8, 30),
-- 9. Piercing Crossbow (Piercing IV, Quick Charge III)
(4, 9, 29), (3, 9, 30),
-- 10. Storm Trident (Loyalty III, Channeling I, Impaling V)
(3, 10, 31), (1, 10, 34), (5, 10, 32),
-- 11. Riptide Launcher (Riptide III, Mending)
(3, 11, 33), (1, 11, 41),
-- 12. Skyfall Mace (Density V, Wind Burst III)
(5, 12, 21), (3, 12, 23),
-- 13. Ocean Diver Helm (Respiration III, Aqua Affinity I)
(3, 13, 7), (1, 13, 8),
-- 14. Nether Tank Chest (Fire Protection IV, Unbreaking III)
(4, 14, 2), (3, 14, 40),
-- 15. Deep Dark Pants (Swift Sneak III, Protection IV)
(3, 15, 12), (4, 15, 1),
-- 16. Feather Striders (Feather Falling IV, Depth Strider III)
(4, 16, 3), (3, 16, 9),
-- 17. Lunge Spear (Lunge III, Sharpness V)
(3, 17, 43), (5, 17, 14),
-- 18. Treasure Rod (Luck of the Sea III, Lure III)
(3, 18, 38), (3, 18, 39),
-- 19. Starter Iron Blade (Knockback II, Fire Aspect II)
(2, 19, 17), (2, 19, 18),
-- 20. Trial Chamber Boots (Protection IV, Feather Falling IV)
(4, 20, 1), (4, 20, 3);

-- =====================================================================
-- VIEWS
-- =====================================================================

-- 1. Complete player build summary 
CREATE VIEW vw_build_summary AS
SELECT
    p.username,
    ti.item_id,
    ti.name AS build_name,
    ti.base AS tool,
    ti.material,
    s.durability,
    s.attack_damage,
    s.enchantability,
    GROUP_CONCAT(
        CONCAT(e.name, ' ', ie.enchantment_level)
        ORDER BY e.name SEPARATOR ', '
    ) AS applied_enchantments,
    SUM(ec.min_cost_base + ec.min_cost_per_level * (ie.enchantment_level - 1)) AS total_min_cost
FROM trial_items ti
JOIN players p
    ON ti.player_id = p.player_id
LEFT JOIN item_stats s
    ON ti.base = s.tool AND ti.material = s.material
LEFT JOIN item_enchantments ie
    ON ti.item_id = ie.item_id
LEFT JOIN enchantments e
    ON ie.enchantment_id = e.enchantment_id
LEFT JOIN enchantment_costs ec
    ON e.enchantment_id = ec.enchantment_id
GROUP BY
    p.username, ti.item_id, ti.name, ti.base, ti.material,
    s.durability, s.attack_damage, s.enchantability;

-- 2. Enchantment reference catalog with calculated max-level enchanting cost
CREATE VIEW vw_enchantment_catalog AS
SELECT
    e.enchantment_id,
    e.name,
    e.type,
    e.compatibility,
    e.max_lvl,
    e.obtainable,
    e.treasure,
    e.curse,
    ec.min_cost_base,
    ec.min_cost_per_level,
    (ec.min_cost_base + ec.min_cost_per_level * (e.max_lvl - 1)) AS max_level_min_cost
FROM enchantments e
JOIN enchantment_costs ec
    ON e.enchantment_id = ec.enchantment_id;

-- 3. list of mutually exclusive enchantment pairs
CREATE VIEW vw_conflict_pairs AS
SELECT
    e1.name AS enchantment_1,
    e2.name AS enchantment_2,
    e1.type AS category
FROM enchantment_conflicts c
JOIN enchantments e1
    ON c.enchantment_a = e1.enchantment_id
JOIN enchantments e2
    ON c.enchantment_b = e2.enchantment_id;
   
-- =====================================================================
-- 5 SHOWCASE SQL QUERIES 
-- =====================================================================

-- 1. Search all enchantments compatible with a Sword (excluding curses),
--    ordered by max-level enchanting-table cost
SELECT
    e.name,
    e.max_lvl,
    e.obtainable,
    e.treasure,
    (ec.min_cost_base + ec.min_cost_per_level * (e.max_lvl - 1)) AS max_level_min_cost
FROM enchantments e
JOIN enchantment_costs ec
    ON e.enchantment_id = ec.enchantment_id
WHERE (e.compatibility LIKE '%sword%' OR e.compatibility = 'all durable items')
  AND e.curse = 0
ORDER BY max_level_min_cost DESC, e.name;

-- 2. Rank all saved builds by total minimum enchanting-table cost,
--    showing owner, tool, material, and enchantment count
SELECT
    p.username,
    ti.name AS build_name,
    ti.base AS tool,
    ti.material,
    COUNT(ie.enchantment_id) AS enchantment_count,
    SUM(ie.enchantment_level) AS total_levels,
    SUM(ec.min_cost_base + ec.min_cost_per_level * (ie.enchantment_level - 1)) AS total_min_cost
FROM trial_items ti
JOIN players p
    ON ti.player_id = p.player_id
JOIN item_enchantments ie
    ON ti.item_id = ie.item_id
JOIN enchantment_costs ec
    ON ie.enchantment_id = ec.enchantment_id
GROUP BY ti.item_id, p.username, ti.name, ti.base, ti.material
ORDER BY total_min_cost DESC;

-- 3. Conflict validation: find any saved builds that contain mutually
--    exclusive enchantments (returns 0 rows when all builds are valid)
SELECT
    ti.item_id,
    ti.name AS build_name,
    e1.name AS enchantment_1,
    e2.name AS enchantment_2
FROM trial_items ti
JOIN item_enchantments ie1
    ON ti.item_id = ie1.item_id
JOIN item_enchantments ie2
    ON ti.item_id = ie2.item_id
   AND ie1.enchantment_id < ie2.enchantment_id
JOIN enchantment_conflicts c
    ON ie1.enchantment_id = c.enchantment_a
   AND ie2.enchantment_id = c.enchantment_b
JOIN enchantments e1
    ON c.enchantment_a = e1.enchantment_id
JOIN enchantments e2
    ON c.enchantment_b = e2.enchantment_id;

-- 4. Most popular enchantments across all player builds,
--    showing usage count and average applied level
SELECT
    e.name,
    e.type,
    COUNT(ie.item_id) AS times_used,
    ROUND(AVG(ie.enchantment_level), 2) AS avg_level
FROM enchantments e
JOIN item_enchantments ie
    ON e.enchantment_id = ie.enchantment_id
GROUP BY e.enchantment_id, e.name, e.type
HAVING COUNT(ie.item_id) >= 2
ORDER BY times_used DESC, avg_level DESC;

-- 5. Find the highest-damage material for each weapon type in item_stats
SELECT
    s.tool,
    s.material,
    s.attack_damage,
    s.durability,
    s.enchantability
FROM item_stats s
WHERE s.attack_damage = (
    SELECT MAX(s2.attack_damage)
    FROM item_stats s2
    WHERE s2.tool = s.tool
)
ORDER BY s.attack_damage DESC, s.durability DESC;

-- =====================================================================
-- VIEW VERIFICATION QUERIES
-- =====================================================================
SELECT * FROM vw_build_summary LIMIT 10;
SELECT * FROM vw_enchantment_catalog WHERE type = 'Weapon';
SELECT * FROM vw_conflict_pairs;