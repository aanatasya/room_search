-- ============================================================================
-- 國立暨南國際大學管理學院 — 空間查詢、預約借用與課程排課整合系統
-- Database Schema & Initial Seed Data (MySQL / MariaDB Compatible)
-- ============================================================================

CREATE DATABASE IF NOT EXISTS ncnu_cm_system
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE ncnu_cm_system;

-- ----------------------------------------------------------------------------
-- 1. 使用者與帳號權限表 (Users & Roles — 對應 auth.js / login.html)
-- ----------------------------------------------------------------------------
DROP TABLE IF EXISTS courses;
DROP TABLE IF EXISTS bookings;
DROP TABLE IF EXISTS rooms;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
  username VARCHAR(50) PRIMARY KEY COMMENT '使用者帳號',
  password VARCHAR(255) NOT NULL COMMENT '登入密碼',
  name VARCHAR(100) NOT NULL COMMENT '顯示姓名',
  role ENUM('student', 'teacher', 'admin') NOT NULL DEFAULT 'student' COMMENT '身分角色',
  approved BOOLEAN NOT NULL DEFAULT FALSE COMMENT '管理員審核狀態',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

INSERT INTO users (username, password, name, role, approved) VALUES
('admin', 'admin123', 'Administrator', 'admin', TRUE),
('teacher1', '123', 'Prof. Wang', 'teacher', TRUE),
('student1', '123', 'Student Demo', 'student', TRUE);

-- ----------------------------------------------------------------------------
-- 2. 管理學院教室空間資料表 (Rooms — 對應 roomsearch_1.html)
-- ----------------------------------------------------------------------------
CREATE TABLE rooms (
  room_code VARCHAR(20) PRIMARY KEY COMMENT '教室編號 (如 206, 268, B24)',
  room_name VARCHAR(120) NOT NULL COMMENT '教室名稱',
  floor VARCHAR(10) NOT NULL COMMENT '樓層 (B, 2, 3, 4)',
  capacity INT NOT NULL COMMENT '容納人數',
  managing_unit VARCHAR(20) NOT NULL COMMENT '管理單位代碼 (IBS, CM, MIS, FIN, ECON, TOUR)',
  room_type VARCHAR(50) NOT NULL COMMENT '空間類型 (classroom, hall, case room, seminar room, meeting room)',
  equipment TEXT COMMENT '設備清單 (逗號分隔)',
  photo_url VARCHAR(255) DEFAULT NULL COMMENT '教室實景照片路徑',
  pin_x INT DEFAULT 50 COMMENT '平面圖 X 座標百分比 (5-95)',
  pin_y INT DEFAULT 50 COMMENT '平面圖 Y 座標百分比 (5-95)',
  pano_url VARCHAR(255) DEFAULT NULL COMMENT '360度全景圖網址'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

INSERT INTO rooms (room_code, room_name, floor, capacity, managing_unit, room_type, equipment, photo_url, pin_x, pin_y, pano_url) VALUES
('206', 'General Classroom (一般教室)', '2', 40, 'IBS', 'classroom', 'Projector, Screen', 'images/206.jpg', 62, 28, 'https://pannellum.org/images/cerro-toco-0.jpg'),
('207', 'General Classroom (一般教室)', '2', 40, 'IBS', 'classroom', 'Projector, Screen', 'images/207.jpg', 67, 28, 'https://pannellum.org/images/alma.jpg'),
('212', 'General Classroom (一般教室)', '2', 40, 'FIN', 'classroom', 'Projector, Screen', 'images/212.jpg', 79, 43, 'https://pannellum.org/images/cerro-toco-0.jpg'),
('213', 'Case Room (個案教室)', '2', 50, 'CM', 'case room', 'Projector, Screen, Wireless mic, Amplifier', 'images/213.jpg', 79, 53, 'https://pannellum.org/images/jfk.jpg'),
('215', 'Case Room (個案教室)', '2', 100, 'CM', 'case room', 'Projector, Screen, Podium, Wireless mic', 'images/215.jpg', 79, 63, 'https://pannellum.org/images/buda.jpg'),
('217', 'Small Seminar Room (小型研討室)', '2', 20, 'FIN', 'seminar room', 'Projector, Mobile whiteboard', 'images/217.jpg', 78, 73, 'https://pannellum.org/images/alma.jpg'),
('226', 'Buffett Hall (巴菲特講堂)', '2', 80, 'CM', 'hall', 'Projector, Screen, Podium, Wireless mic, Air conditioner', 'images/228.jpg', 61, 81, 'https://pannellum.org/images/jfk.jpg'),
('228', 'Jobs Hall (賈伯斯講堂)', '2', 80, 'CM', 'hall', 'Projector, Screen, Podium, Wireless mic, Air conditioner, Amplifier', 'images/228.jpg', 54, 81, 'https://pannellum.org/images/buda.jpg'),
('241', 'Drucker Hall (杜拉克講堂)', '2', 100, 'CM', 'hall', 'Projector, Screen, Podium, Wireless mic, Air conditioner', 'images/241.jpg', 24, 81, 'https://pannellum.org/images/jfk.jpg'),
('260', 'Ohmae Hall (大前研一講堂)', '2', 120, 'CM', 'hall', 'Projector, Screen, Podium, Wireless mic, Air conditioner, Whiteboard', 'images/260.jpg', 16, 32, 'https://pannellum.org/images/buda.jpg'),
('268', 'Smith Hall (史密斯講堂)', '2', 270, 'CM', 'hall', 'Projector, Screen, AV control system, Amplifier, Wireless mic, Whiteboard, Podium, Air conditioner', 'images/268.jpg', 32, 35, 'https://pannellum.org/images/jfk.jpg'),
('371', 'Coase Hall (科斯講堂)', '3', 250, 'CM', 'hall', 'Projector, Screen, AV control system, Amplifier, Wireless mic, Whiteboard, Podium, Air conditioner', 'images/268.jpg', 32, 35, 'https://pannellum.org/images/buda.jpg'),
('432', 'IBS Meeting Room (國企所會議室)', '4', 20, 'IBS', 'meeting room', 'Projector, Screen, Wi-Fi, Wired network, Glass whiteboard, Air conditioner, Fan', 'images/255.jpg', 61, 81, 'https://pannellum.org/images/buda.jpg'),
('457', 'General Classroom (管457 一般教室)', '4', 60, 'CM', 'classroom', 'Whiteboard, Podium, Air conditioner', 'images/212.jpg', 15, 44, 'https://pannellum.org/images/alma.jpg');

-- ----------------------------------------------------------------------------
-- 3. 空間與物品預約借用紀錄表 (Bookings — 對應 booking.html)
-- ----------------------------------------------------------------------------
CREATE TABLE bookings (
  booking_id VARCHAR(36) PRIMARY KEY COMMENT '預約單號',
  room_code VARCHAR(20) NOT NULL COMMENT '借用教室編號',
  username VARCHAR(50) NOT NULL COMMENT '申請人帳號',
  booking_date DATE NOT NULL COMMENT '借用日期',
  start_hour INT NOT NULL COMMENT '開始時間 (8-21)',
  end_hour INT NOT NULL COMMENT '結束時間 (9-22)',
  borrowed_items TEXT COMMENT '借用物品清單',
  purpose VARCHAR(255) DEFAULT NULL COMMENT '借用事由',
  status ENUM('pending', 'approved', 'rejected') NOT NULL DEFAULT 'pending' COMMENT '審核狀態',
  admin_comment VARCHAR(255) DEFAULT NULL COMMENT '管理員審核備註',
  lent_at DATETIME DEFAULT NULL COMMENT '設備領取時間',
  returned_at DATETIME DEFAULT NULL COMMENT '設備歸還時間',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_booking_room FOREIGN KEY (room_code) REFERENCES rooms(room_code) ON DELETE CASCADE,
  CONSTRAINT fk_booking_user FOREIGN KEY (username) REFERENCES users(username) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

INSERT INTO bookings (booking_id, room_code, username, booking_date, start_hour, end_hour, borrowed_items, purpose, status, admin_comment) VALUES
('bk001', '206', 'student1', '2026-12-15', 14, 16, 'Room key, Projector remote', '資管系專題小組討論', 'approved', '請準時歸還鑰匙');

-- ----------------------------------------------------------------------------
-- 4. 課程排課資料表 (Courses — 對應 courseschedule.html)
-- ----------------------------------------------------------------------------
CREATE TABLE courses (
  course_id INT AUTO_INCREMENT PRIMARY KEY COMMENT '排課流水號',
  course_name VARCHAR(120) NOT NULL COMMENT '課程名稱',
  teacher_username VARCHAR(50) NOT NULL COMMENT '授課教師帳號',
  room_code VARCHAR(20) NOT NULL COMMENT '上課教室編號',
  course_date DATE NOT NULL COMMENT '上課日期',
  start_time TIME NOT NULL COMMENT '上課開始時間',
  end_time TIME NOT NULL COMMENT '上課結束時間',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_course_teacher FOREIGN KEY (teacher_username) REFERENCES users(username) ON DELETE CASCADE,
  CONSTRAINT fk_course_room FOREIGN KEY (room_code) REFERENCES rooms(room_code) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

INSERT INTO courses (course_name, teacher_username, room_code, course_date, start_time, end_time) VALUES
('Software Engineering (軟體工程)', 'teacher1', '228', '2026-12-14', '09:00:00', '12:00:00'),
('System Analysis and Design (系統分析與設計)', 'teacher1', '206', '2026-12-16', '13:00:00', '16:00:00');
