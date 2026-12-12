CREATE DATABASE IF NOT EXISTS tickethub;
USE tickethub;

CREATE TABLE ACCOUNT (
    AccountID     INT AUTO_INCREMENT PRIMARY KEY,
    Email         VARCHAR(100) NOT NULL UNIQUE,
    Name          VARCHAR(100) NOT NULL,
    PasswordHash  VARCHAR(255) NOT NULL,
    CreatedAt     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    Role          ENUM('Admin', 'Organizer', 'User') NOT NULL
);

CREATE TABLE ADMIN (
    AccountID   INT PRIMARY KEY,
    Department  VARCHAR(50) NOT NULL,
    CONSTRAINT fk_admin_account FOREIGN KEY (AccountID)
        REFERENCES ACCOUNT(AccountID) ON DELETE CASCADE
);

CREATE TABLE ORGANIZER (
    AccountID    INT PRIMARY KEY,
    CompanyName  VARCHAR(100) NOT NULL,
    IsVerified   BOOLEAN NOT NULL DEFAULT FALSE,
    VerifiedBy   INT NULL,
    VerifiedAt   DATETIME NULL,
    CONSTRAINT fk_org_account FOREIGN KEY (AccountID)
        REFERENCES ACCOUNT(AccountID) ON DELETE CASCADE,
    CONSTRAINT fk_org_verifier FOREIGN KEY (VerifiedBy)
        REFERENCES ADMIN(AccountID)
);

CREATE TABLE REGISTERED_USER (
    AccountID  INT PRIMARY KEY,
    Phone      VARCHAR(20),
    CONSTRAINT fk_user_account FOREIGN KEY (AccountID)
        REFERENCES ACCOUNT(AccountID) ON DELETE CASCADE
);

CREATE TABLE VENUE (
    VenueID    INT AUTO_INCREMENT PRIMARY KEY,
    VenueName  VARCHAR(100) NOT NULL,
    Street     VARCHAR(100) NOT NULL,
    City       VARCHAR(50)  NOT NULL,
    State      CHAR(2)      NOT NULL,
    ZipCode    VARCHAR(10)  NOT NULL,
    CONSTRAINT uq_venue_address UNIQUE (Street, City, State, ZipCode)
);

CREATE TABLE SECTION (
    VenueID      INT NOT NULL,
    SectionName  VARCHAR(30) NOT NULL,
    Capacity     INT NOT NULL CHECK (Capacity > 0),
    PRIMARY KEY (VenueID, SectionName),
    CONSTRAINT fk_section_venue FOREIGN KEY (VenueID)
        REFERENCES VENUE(VenueID) ON DELETE CASCADE
);

CREATE TABLE PRICE_ZONE (
    VenueID   INT NOT NULL,
    ZoneName  VARCHAR(30) NOT NULL,
    PRIMARY KEY (VenueID, ZoneName),
    CONSTRAINT fk_zone_venue FOREIGN KEY (VenueID)
        REFERENCES VENUE(VenueID) ON DELETE CASCADE
);

CREATE TABLE SEAT (
    SeatID       INT AUTO_INCREMENT PRIMARY KEY,
    RowNo        VARCHAR(5)  NOT NULL,
    SeatNumber   INT NOT NULL CHECK (SeatNumber > 0),
    VenueID      INT NOT NULL,
    SectionName  VARCHAR(30) NOT NULL,
    ZoneName     VARCHAR(30) NOT NULL,
    CONSTRAINT uq_seat_position UNIQUE (VenueID, SectionName, RowNo, SeatNumber),
    CONSTRAINT fk_seat_section FOREIGN KEY (VenueID, SectionName)
        REFERENCES SECTION(VenueID, SectionName),
    CONSTRAINT fk_seat_zone FOREIGN KEY (VenueID, ZoneName)
        REFERENCES PRICE_ZONE(VenueID, ZoneName)
);

CREATE TABLE EVENT (
    EventID      INT AUTO_INCREMENT PRIMARY KEY,
    EventName    VARCHAR(100) NOT NULL,
    Category     VARCHAR(30)  NOT NULL,
    StartTime    DATETIME NOT NULL,
    EndTime      DATETIME NOT NULL,
    Status       ENUM('Pending', 'Rejected', 'Scheduled', 'Cancelled', 'Completed')
                 NOT NULL DEFAULT 'Pending',
    SubmittedAt  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    VenueID      INT NOT NULL,
    OrganizerID  INT NOT NULL,
    ReviewedBy   INT NULL,
    ReviewedAt   DATETIME NULL,
    Decision     ENUM('Approved', 'Rejected') NULL,
    CancelledAt  DATETIME NULL,
    CONSTRAINT uq_event_venue_time UNIQUE (VenueID, StartTime),
    CONSTRAINT uq_event_venue UNIQUE (EventID, VenueID),
    CONSTRAINT chk_event_time CHECK (EndTime > StartTime),
    CONSTRAINT fk_event_venue FOREIGN KEY (VenueID) REFERENCES VENUE(VenueID),
    CONSTRAINT fk_event_organizer FOREIGN KEY (OrganizerID) REFERENCES ORGANIZER(AccountID),
    CONSTRAINT fk_event_reviewer FOREIGN KEY (ReviewedBy) REFERENCES ADMIN(AccountID)
);

CREATE TABLE PERFORMER (
    PerformerID    INT AUTO_INCREMENT PRIMARY KEY,
    PerformerName  VARCHAR(100) NOT NULL,
    Genre          VARCHAR(50)
);

CREATE TABLE FEATURES (
    EventID           INT NOT NULL,
    PerformerID       INT NOT NULL,
    PerformanceOrder  INT NOT NULL CHECK (PerformanceOrder > 0),
    PRIMARY KEY (EventID, PerformerID),
    CONSTRAINT uq_features_order UNIQUE (EventID, PerformanceOrder),
    CONSTRAINT fk_features_event FOREIGN KEY (EventID) REFERENCES EVENT(EventID),
    CONSTRAINT fk_features_performer FOREIGN KEY (PerformerID) REFERENCES PERFORMER(PerformerID)
);

CREATE TABLE PRICED_FOR (
    EventID   INT NOT NULL,
    VenueID   INT NOT NULL,
    ZoneName  VARCHAR(30) NOT NULL,
    Price     DECIMAL(8,2) NOT NULL CHECK (Price >= 0),
    PRIMARY KEY (EventID, ZoneName),
    CONSTRAINT fk_priced_event FOREIGN KEY (EventID, VenueID)
        REFERENCES EVENT(EventID, VenueID),
    CONSTRAINT fk_priced_zone FOREIGN KEY (VenueID, ZoneName)
        REFERENCES PRICE_ZONE(VenueID, ZoneName)
);

CREATE TABLE EVENT_SEAT_INVENTORY (
    EventID     INT NOT NULL,
    SeatID      INT NOT NULL,
    SeatStatus  ENUM('Available', 'Held', 'Sold') NOT NULL DEFAULT 'Available',
    PRIMARY KEY (EventID, SeatID),
    CONSTRAINT fk_inv_event FOREIGN KEY (EventID) REFERENCES EVENT(EventID),
    CONSTRAINT fk_inv_seat FOREIGN KEY (SeatID) REFERENCES SEAT(SeatID)
);

CREATE TABLE CANCELLATION_REQUEST (
    RequestID    INT AUTO_INCREMENT PRIMARY KEY,
    Reason       VARCHAR(255) NOT NULL,
    Status       ENUM('Pending', 'Approved', 'Rejected') NOT NULL DEFAULT 'Pending',
    RequestedAt  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    EventID      INT NOT NULL,
    OrganizerID  INT NOT NULL,
    DecidedBy    INT NULL,
    DecidedAt    DATETIME NULL,
    CONSTRAINT fk_cr_event FOREIGN KEY (EventID) REFERENCES EVENT(EventID),
    CONSTRAINT fk_cr_organizer FOREIGN KEY (OrganizerID) REFERENCES ORGANIZER(AccountID),
    CONSTRAINT fk_cr_admin FOREIGN KEY (DecidedBy) REFERENCES ADMIN(AccountID)
);

CREATE TABLE GUEST_CHECKOUT (
    GuestID     INT AUTO_INCREMENT PRIMARY KEY,
    GuestName   VARCHAR(100) NOT NULL,
    GuestEmail  VARCHAR(100) NOT NULL,
    CreatedAt   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE SEAT_HOLD (
    HoldID     INT AUTO_INCREMENT PRIMARY KEY,
    HeldAt     DATETIME NOT NULL,
    ExpiresAt  DATETIME NOT NULL,
    EventID    INT NOT NULL,
    SeatID     INT NOT NULL,
    UserID     INT NULL,
    GuestID    INT NULL,
    CONSTRAINT chk_hold_time CHECK (ExpiresAt > HeldAt),
    CONSTRAINT chk_hold_owner CHECK ((UserID IS NULL) <> (GuestID IS NULL)),
    CONSTRAINT fk_hold_inventory FOREIGN KEY (EventID, SeatID)
        REFERENCES EVENT_SEAT_INVENTORY(EventID, SeatID),
    CONSTRAINT fk_hold_user FOREIGN KEY (UserID) REFERENCES REGISTERED_USER(AccountID),
    CONSTRAINT fk_hold_guest FOREIGN KEY (GuestID) REFERENCES GUEST_CHECKOUT(GuestID)
);

CREATE TABLE ORDERS (
    OrderID      INT AUTO_INCREMENT PRIMARY KEY,
    OrderTime    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    OrderStatus  ENUM('Paid', 'Refunded') NOT NULL DEFAULT 'Paid',
    EventID      INT NOT NULL,
    UserID       INT NULL,
    GuestID      INT NULL UNIQUE,
    CONSTRAINT chk_order_owner CHECK ((UserID IS NULL) <> (GuestID IS NULL)),
    CONSTRAINT fk_order_event FOREIGN KEY (EventID) REFERENCES EVENT(EventID),
    CONSTRAINT fk_order_user FOREIGN KEY (UserID) REFERENCES REGISTERED_USER(AccountID),
    CONSTRAINT fk_order_guest FOREIGN KEY (GuestID) REFERENCES GUEST_CHECKOUT(GuestID)
);

CREATE TABLE TICKET (
    TicketID      INT AUTO_INCREMENT PRIMARY KEY,
    TicketPrice   DECIMAL(8,2) NOT NULL CHECK (TicketPrice >= 0),
    TicketStatus  ENUM('Active', 'Refunded') NOT NULL DEFAULT 'Active',
    EventID       INT NOT NULL,
    SeatID        INT NOT NULL,
    OrderID       INT NOT NULL,
    CONSTRAINT fk_ticket_inventory FOREIGN KEY (EventID, SeatID)
        REFERENCES EVENT_SEAT_INVENTORY(EventID, SeatID),
    CONSTRAINT fk_ticket_order FOREIGN KEY (OrderID) REFERENCES ORDERS(OrderID)
);

CREATE TABLE PAYMENT (
    PaymentID  INT AUTO_INCREMENT PRIMARY KEY,
    Amount     DECIMAL(10,2) NOT NULL CHECK (Amount >= 0),
    Method     ENUM('Credit Card', 'Debit Card', 'PayPal') NOT NULL,
    PayStatus  ENUM('Pending', 'Completed', 'Failed') NOT NULL DEFAULT 'Pending',
    PaidAt     DATETIME NULL,
    OrderID    INT NOT NULL UNIQUE,
    CONSTRAINT fk_payment_order FOREIGN KEY (OrderID) REFERENCES ORDERS(OrderID)
);

CREATE TABLE REFUND (
    RefundID      INT AUTO_INCREMENT PRIMARY KEY,
    RefundType    ENUM('Customer', 'Automatic') NOT NULL,
    RefundAmount  DECIMAL(10,2) NOT NULL CHECK (RefundAmount >= 0),
    RefundStatus  ENUM('Pending', 'Approved', 'Rejected') NOT NULL DEFAULT 'Pending',
    RequestedAt   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    OrderID       INT NOT NULL,
    ProcessedBy   INT NULL,
    ProcessedAt   DATETIME NULL,
    CONSTRAINT fk_refund_order FOREIGN KEY (OrderID) REFERENCES ORDERS(OrderID),
    CONSTRAINT fk_refund_admin FOREIGN KEY (ProcessedBy) REFERENCES ADMIN(AccountID)
);

-- Indexes
CREATE INDEX idx_event_category_start ON EVENT (Category, StartTime);
CREATE INDEX idx_event_status_start   ON EVENT (Status, StartTime);
CREATE INDEX idx_orders_status_time   ON ORDERS (OrderStatus, OrderTime);
CREATE INDEX idx_ticket_event_status  ON TICKET (EventID, TicketStatus);
CREATE INDEX idx_hold_expires         ON SEAT_HOLD (ExpiresAt);

-- View
CREATE VIEW v_event_sales AS
SELECT E.EventID,
       E.EventName,
       E.OrganizerID,
       E.Status,
       (SELECT COUNT(*)
          FROM TICKET T
         WHERE T.EventID = E.EventID AND T.TicketStatus = 'Active') AS SoldCnt,
       (SELECT COALESCE(SUM(P.Amount), 0)
          FROM ORDERS O JOIN PAYMENT P ON P.OrderID = O.OrderID
         WHERE O.EventID = E.EventID AND O.OrderStatus = 'Paid')    AS Revenue
FROM EVENT E;

DELIMITER $$

-- Function
CREATE FUNCTION fn_event_capacity(p_event_id INT)
RETURNS INT
READS SQL DATA
BEGIN
    DECLARE v_capacity INT;
    SELECT SUM(S.Capacity) INTO v_capacity
      FROM EVENT E JOIN SECTION S ON S.VenueID = E.VenueID
     WHERE E.EventID = p_event_id;
    RETURN COALESCE(v_capacity, 0);
END$$

-- Procedure
CREATE PROCEDURE sp_create_inventory(IN p_event_id INT)
BEGIN
    INSERT INTO EVENT_SEAT_INVENTORY (EventID, SeatID, SeatStatus)
    SELECT E.EventID, S.SeatID, 'Available'
      FROM EVENT E JOIN SEAT S ON S.VenueID = E.VenueID
     WHERE E.EventID = p_event_id;
END$$

-- Triggers
CREATE TRIGGER trg_ticket_before_insert
BEFORE INSERT ON TICKET
FOR EACH ROW
BEGIN
    IF NEW.EventID <> (SELECT EventID FROM ORDERS WHERE OrderID = NEW.OrderID) THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'All tickets in an order must belong to the order''s event';
    END IF;
    IF (SELECT SeatStatus FROM EVENT_SEAT_INVENTORY
         WHERE EventID = NEW.EventID AND SeatID = NEW.SeatID) = 'Sold' THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Seat is already sold for this event';
    END IF;
END$$

CREATE TRIGGER trg_ticket_after_insert
AFTER INSERT ON TICKET
FOR EACH ROW
BEGIN
    UPDATE EVENT_SEAT_INVENTORY
       SET SeatStatus = 'Sold'
     WHERE EventID = NEW.EventID AND SeatID = NEW.SeatID;
END$$

CREATE TRIGGER trg_ticket_after_refund
AFTER UPDATE ON TICKET
FOR EACH ROW
BEGIN
    IF OLD.TicketStatus = 'Active' AND NEW.TicketStatus = 'Refunded'
       AND (SELECT Status FROM EVENT WHERE EventID = NEW.EventID) <> 'Cancelled' THEN
        UPDATE EVENT_SEAT_INVENTORY
           SET SeatStatus = 'Available'
         WHERE EventID = NEW.EventID AND SeatID = NEW.SeatID;
    END IF;
END$$

DELIMITER ;
