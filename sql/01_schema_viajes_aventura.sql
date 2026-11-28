CREATE DATABASE IF NOT EXISTS viajes_aventura
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE viajes_aventura;

SET FOREIGN_KEY_CHECKS = 0;

DROP TABLE IF EXISTS trip_progress;
DROP TABLE IF EXISTS reservation_passengers;
DROP TABLE IF EXISTS reservations;
DROP TABLE IF EXISTS package_departures;
DROP TABLE IF EXISTS packages_destinations;
DROP TABLE IF EXISTS packages;
DROP TABLE IF EXISTS destinations;
DROP TABLE IF EXISTS users;

SET FOREIGN_KEY_CHECKS = 1;

-- 1. Users (clients and administrators)
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(150) NOT NULL UNIQUE,
    full_name VARCHAR(150) NOT NULL,
    role VARCHAR(30) NOT NULL DEFAULT 'client',
    password_hash VARCHAR(255) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_users_role CHECK (role IN ('client', 'admin'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. Destinations catalog (logical deletion via is_active)
CREATE TABLE destinations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    country VARCHAR(100) NOT NULL,
    description TEXT NULL,
    base_cost DECIMAL(10, 2) NOT NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    CONSTRAINT chk_destinations_base_cost CHECK (base_cost > 0),
    CONSTRAINT chk_destinations_is_active CHECK (is_active IN (0, 1)),
    CONSTRAINT uq_destinations_name_country UNIQUE (name, country)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. Travel packages
CREATE TABLE packages (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    description TEXT NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_packages_is_active CHECK (is_active IN (0, 1))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. Package <-> Destination ordered itinerary
CREATE TABLE packages_destinations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    package_id INT NOT NULL,
    destination_id INT NOT NULL,
    visit_order INT NOT NULL,
    CONSTRAINT chk_pkg_dest_order CHECK (visit_order > 0),
    CONSTRAINT uq_pkg_dest_pair UNIQUE (package_id, destination_id),
    CONSTRAINT uq_pkg_dest_order UNIQUE (package_id, visit_order),
    CONSTRAINT fk_pkg_dest_package FOREIGN KEY (package_id)
        REFERENCES packages(id) ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_pkg_dest_destination FOREIGN KEY (destination_id)
        REFERENCES destinations(id) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 5. Scheduled departures and slot availability
CREATE TABLE package_departures (
    id INT AUTO_INCREMENT PRIMARY KEY,
    package_id INT NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    total_slots INT NOT NULL,
    available_slots INT NOT NULL,
    CONSTRAINT chk_departures_dates CHECK (end_date >= start_date),
    CONSTRAINT chk_departures_price CHECK (price > 0),
    CONSTRAINT chk_departures_total_slots CHECK (total_slots > 0),
    CONSTRAINT chk_departures_available_slots CHECK (available_slots >= 0 AND available_slots <= total_slots),
    CONSTRAINT fk_departures_package FOREIGN KEY (package_id)
        REFERENCES packages(id) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 6. Reservations with frozen unit price
CREATE TABLE reservations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    departure_id INT NOT NULL,
    reservation_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    passenger_count INT NOT NULL,
    unit_price_frozen DECIMAL(10, 2) NOT NULL,
    total_paid DECIMAL(10, 2) NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'confirmed',
    CONSTRAINT chk_reservations_passenger_count CHECK (passenger_count > 0),
    CONSTRAINT chk_reservations_unit_price CHECK (unit_price_frozen > 0),
    CONSTRAINT chk_reservations_total_paid CHECK (total_paid >= 0),
    CONSTRAINT chk_reservations_status CHECK (status IN ('pending', 'confirmed', 'cancelled')),
    CONSTRAINT fk_reservations_user FOREIGN KEY (user_id)
        REFERENCES users(id) ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_reservations_departure FOREIGN KEY (departure_id)
        REFERENCES package_departures(id) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 7. Passengers per reservation
CREATE TABLE reservation_passengers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    reservation_id INT NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    document_id VARCHAR(50) NOT NULL,
    CONSTRAINT fk_res_passengers_reservation FOREIGN KEY (reservation_id)
        REFERENCES reservations(id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 8. Operational trip progress per passenger
CREATE TABLE trip_progress (
    id INT AUTO_INCREMENT PRIMARY KEY,
    passenger_id INT NOT NULL,
    updated_by INT NOT NULL,
    stage_name VARCHAR(100) NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'in_progress',
    notes TEXT NULL,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_trip_progress_status CHECK (status IN ('pending', 'in_progress', 'completed', 'incident')),
    CONSTRAINT fk_trip_progress_passenger FOREIGN KEY (passenger_id)
        REFERENCES reservation_passengers(id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_trip_progress_admin FOREIGN KEY (updated_by)
        REFERENCES users(id) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;