USE tickethub;

INSERT INTO ACCOUNT (AccountID, Email, Name, PasswordHash, CreatedAt, Role) VALUES
(1,    'alice.chen@tickethub.com',   'Alice Chen',   SHA2('admin1pw', 256), '2026-01-05 09:00:00', 'Admin'),
(2,    'brian.lee@tickethub.com',    'Brian Lee',    SHA2('admin2pw', 256), '2026-01-05 09:10:00', 'Admin'),
(3,    'carol.diaz@tickethub.com',   'Carol Diaz',   SHA2('admin3pw', 256), '2026-01-06 10:00:00', 'Admin'),
(4,    'david.park@tickethub.com',   'David Park',   SHA2('admin4pw', 256), '2026-02-01 08:30:00', 'Admin'),
(5,    'emma.wong@tickethub.com',    'Emma Wong',    SHA2('admin5pw', 256), '2026-02-15 11:00:00', 'Admin'),
(6,    'frank.liu@tickethub.com',    'Frank Liu',    SHA2('admin6pw', 256), '2026-03-01 09:45:00', 'Admin'),
(7,    'grace.kim@tickethub.com',    'Grace Kim',    SHA2('admin7pw', 256), '2026-03-10 14:20:00', 'Admin'),
(301,  'henry.zhao@baylive.com',     'Henry Zhao',   SHA2('org301pw', 256), '2026-04-01 10:00:00', 'Organizer'),
(302,  'irene.patel@techconf.com',   'Irene Patel',  SHA2('org302pw', 256), '2026-04-03 13:00:00', 'Organizer'),
(303,  'jack.moore@laughfest.com',   'Jack Moore',   SHA2('org303pw', 256), '2026-04-10 15:30:00', 'Organizer'),
(304,  'karen.singh@indiewave.com',  'Karen Singh',  SHA2('org304pw', 256), '2026-05-02 09:00:00', 'Organizer'),
(305,  'leo.garcia@prosports.com',   'Leo Garcia',   SHA2('org305pw', 256), '2026-05-20 16:00:00', 'Organizer'),
(306,  'mia.brown@campusarts.org',   'Mia Brown',    SHA2('org306pw', 256), '2026-06-11 12:00:00', 'Organizer'),
(307,  'nathan.scott@newstage.com',  'Nathan Scott', SHA2('org307pw', 256), '2026-11-15 10:00:00', 'Organizer'),
(5001, 'olivia.martin@gmail.com',    'Olivia Martin', SHA2('user5001pw', 256), '2026-06-01 18:00:00', 'User'),
(5002, 'peter.nguyen@gmail.com',     'Peter Nguyen',  SHA2('user5002pw', 256), '2026-06-15 19:30:00', 'User'),
(5003, 'quinn.taylor@yahoo.com',     'Quinn Taylor',  SHA2('user5003pw', 256), '2026-07-04 12:00:00', 'User'),
(5004, 'rachel.adams@outlook.com',   'Rachel Adams',  SHA2('user5004pw', 256), '2026-07-20 08:15:00', 'User'),
(5005, 'sam.wilson@gmail.com',       'Sam Wilson',    SHA2('user5005pw', 256), '2026-08-02 21:00:00', 'User'),
(5006, 'tina.lopez@gmail.com',       'Tina Lopez',    SHA2('user5006pw', 256), '2026-08-30 17:45:00', 'User'),
(5007, 'victor.hall@yahoo.com',      'Victor Hall',   SHA2('user5007pw', 256), '2026-09-12 10:30:00', 'User');

INSERT INTO ADMIN (AccountID, Department) VALUES
(1, 'Operations'), (2, 'Finance'), (3, 'Customer Support'), (4, 'Venue Management'),
(5, 'Operations'), (6, 'Security'), (7, 'Customer Support');

INSERT INTO ORGANIZER (AccountID, CompanyName, IsVerified, VerifiedBy, VerifiedAt) VALUES
(301, 'Bay Live Productions',  TRUE,  1, '2026-04-02 09:00:00'),
(302, 'TechConf Inc.',         TRUE,  1, '2026-04-04 10:00:00'),
(303, 'LaughFest Events',      TRUE,  2, '2026-04-11 11:00:00'),
(304, 'Indie Wave Music',      TRUE,  2, '2026-05-03 09:30:00'),
(305, 'ProSports Promotions',  TRUE,  3, '2026-05-21 14:00:00'),
(306, 'Campus Arts Club',      TRUE,  3, '2026-06-12 10:00:00'),
(307, 'New Stage Co.',         FALSE, NULL, NULL);

INSERT INTO REGISTERED_USER (AccountID, Phone) VALUES
(5001, '408-555-0101'), (5002, '408-555-0102'), (5003, '650-555-0103'), (5004, '415-555-0104'),
(5005, '510-555-0105'), (5006, '408-555-0106'), (5007, '669-555-0107');

INSERT INTO VENUE (VenueID, VenueName, Street, City, State, ZipCode) VALUES
(1, 'Downtown Music Hall',       '100 Market St',     'San Jose',      'CA', '95113'),
(2, 'Bayview Convention Center', '200 Bay Rd',        'San Francisco', 'CA', '94105'),
(3, 'Laugh Lounge',              '35 Comedy Ave',     'Oakland',       'CA', '94612'),
(4, 'Indie Garage',              '12 Mission St',     'San Jose',      'CA', '95112'),
(5, 'Riverside Arena',           '500 River Dr',      'Sacramento',    'CA', '95814'),
(6, 'Palo Alto Theater',         '80 University Ave', 'Palo Alto',     'CA', '94301'),
(7, 'Harbor Pavilion',           '9 Harbor Way',      'Seattle',       'WA', '98101');

INSERT INTO SECTION (VenueID, SectionName, Capacity) VALUES
(1, 'A', 4), (1, 'B', 3),
(2, 'A', 2), (2, 'B', 2),
(3, 'Floor', 1), (4, 'Main', 1), (5, 'Main', 1);

INSERT INTO PRICE_ZONE (VenueID, ZoneName) VALUES
(1, 'Premium'), (1, 'Standard'),
(2, 'Premium'), (2, 'Standard'),
(3, 'General'), (4, 'General'), (5, 'General');

INSERT INTO SEAT (SeatID, RowNo, SeatNumber, VenueID, SectionName, ZoneName) VALUES
(1,  '1', 1, 1, 'A', 'Premium'),
(2,  '1', 2, 1, 'A', 'Premium'),
(3,  '1', 3, 1, 'A', 'Premium'),
(4,  '1', 4, 1, 'A', 'Premium'),
(5,  '1', 1, 1, 'B', 'Standard'),
(6,  '1', 2, 1, 'B', 'Standard'),
(7,  '1', 3, 1, 'B', 'Standard'),
(8,  '1', 1, 2, 'A', 'Premium'),
(9,  '1', 2, 2, 'A', 'Premium'),
(10, '1', 1, 2, 'B', 'Standard'),
(11, '1', 2, 2, 'B', 'Standard'),
(12, '1', 1, 3, 'Floor', 'General'),
(13, '1', 1, 4, 'Main',  'General'),
(14, '1', 1, 5, 'Main',  'General');

INSERT INTO EVENT (EventID, EventName, Category, StartTime, EndTime, Status, SubmittedAt,
                   VenueID, OrganizerID, ReviewedBy, ReviewedAt, Decision, CancelledAt) VALUES
(101, 'Bay Jazz Night',               'Music',      '2026-12-05 19:00:00', '2026-12-05 22:00:00', 'Scheduled', '2026-09-01 10:00:00', 1, 301, 1,    '2026-09-03 09:00:00', 'Approved', NULL),
(102, 'Silicon Valley Tech Summit',   'Conference', '2026-12-10 09:00:00', '2026-12-10 17:00:00', 'Scheduled', '2026-09-05 11:00:00', 2, 302, 2,    '2026-09-07 15:00:00', 'Approved', NULL),
(103, 'Winter Rock Fest',             'Music',      '2026-11-01 18:00:00', '2026-11-01 23:00:00', 'Completed', '2026-08-15 09:00:00', 1, 301, 1,    '2026-08-18 10:00:00', 'Approved', NULL),
(104, 'Comedy Hour',                  'Comedy',     '2026-12-20 20:00:00', '2026-12-20 22:00:00', 'Scheduled', '2026-10-01 13:00:00', 3, 303, 3,    '2026-10-03 09:30:00', 'Approved', NULL),
(105, 'Holiday Symphony',             'Music',      '2026-12-22 19:30:00', '2026-12-22 22:00:00', 'Scheduled', '2026-09-10 08:00:00', 2, 301, 1,    '2026-09-12 16:00:00', 'Approved', NULL),
(106, 'Indie Showcase',               'Music',      '2027-01-15 19:00:00', '2027-01-15 23:00:00', 'Pending',   '2026-11-18 20:00:00', 4, 304, NULL, NULL,                  NULL,       NULL),
(107, 'Riverside Basketball Classic', 'Sports',     '2026-12-28 18:00:00', '2026-12-28 21:00:00', 'Rejected',  '2026-11-01 12:00:00', 5, 305, 2,    '2026-11-04 10:00:00', 'Rejected', NULL),
(108, 'Startup Pitch Day',            'Conference', '2027-01-20 13:00:00', '2027-01-20 18:00:00', 'Pending',   '2026-11-19 09:00:00', 1, 302, NULL, NULL,                  NULL,       NULL);

INSERT INTO PERFORMER (PerformerID, PerformerName, Genre) VALUES
(2001, 'Luna Ray Quartet',       'Jazz'),
(2002, 'The Bay Band',           'Rock'),
(2003, 'Dr. Ana Kim',            'Keynote Speaker'),
(2004, 'Max Laughlin',           'Stand-up Comedy'),
(2005, 'Golden Gate Strings',    'Classical'),
(2006, 'Echo Park',              'Indie'),
(2007, 'Neon Lights',            'Pop');

INSERT INTO FEATURES (EventID, PerformerID, PerformanceOrder) VALUES
(101, 2001, 1), (101, 2007, 2),
(102, 2003, 1),
(103, 2002, 1), (103, 2001, 2),
(104, 2004, 1),
(105, 2005, 1),
(106, 2006, 1),
(108, 2003, 1);

INSERT INTO PRICED_FOR (EventID, VenueID, ZoneName, Price) VALUES
(101, 1, 'Premium', 120.00), (101, 1, 'Standard',  80.00),
(102, 2, 'Premium', 300.00), (102, 2, 'Standard', 150.00),
(103, 1, 'Premium', 100.00), (103, 1, 'Standard',  60.00),
(104, 3, 'General',  40.00),
(105, 2, 'Premium',  90.00), (105, 2, 'Standard',  50.00),
(106, 4, 'General',  35.00),
(108, 1, 'Premium',  50.00), (108, 1, 'Standard',  25.00);

CALL sp_create_inventory(101);
CALL sp_create_inventory(102);
CALL sp_create_inventory(103);
CALL sp_create_inventory(104);
CALL sp_create_inventory(105);

INSERT INTO GUEST_CHECKOUT (GuestID, GuestName, GuestEmail, CreatedAt) VALUES
(1, 'Wendy Clark',   'wendy.clark@gmail.com',   '2026-10-12 20:00:00'),
(2, 'Xavier Young',  'xavier.young@gmail.com',  '2026-10-02 12:00:00'),
(3, 'Yara Ahmed',    'yara.ahmed@outlook.com',  '2026-11-02 09:30:00'),
(4, 'Zack Turner',   'zack.turner@yahoo.com',   '2026-10-25 18:00:00'),
(5, 'Amy Foster',    'amy.foster@gmail.com',    '2026-11-06 14:00:00'),
(6, 'Ben Rivera',    'ben.rivera@gmail.com',    '2026-11-10 21:00:00'),
(7, 'Chloe Evans',   'chloe.evans@outlook.com', '2026-11-23 18:05:00');

INSERT INTO ORDERS (OrderID, OrderTime, OrderStatus, EventID, UserID, GuestID) VALUES
(9001, '2026-10-05 10:00:00', 'Paid', 101, 5001, NULL),
(9002, '2026-10-12 20:05:00', 'Paid', 101, NULL, 1),
(9003, '2026-10-20 15:00:00', 'Paid', 101, 5002, NULL),
(9004, '2026-09-15 11:00:00', 'Paid', 103, 5001, NULL),
(9005, '2026-10-02 12:05:00', 'Paid', 103, NULL, 2),
(9006, '2026-10-08 09:00:00', 'Paid', 103, 5003, NULL),
(9007, '2026-11-02 09:35:00', 'Paid', 102, NULL, 3),
(9008, '2026-11-05 13:00:00', 'Paid', 102, 5004, NULL),
(9009, '2026-10-25 18:05:00', 'Paid', 105, NULL, 4),
(9010, '2026-10-28 19:00:00', 'Paid', 105, 5005, NULL),
(9011, '2026-11-06 14:05:00', 'Paid', 102, NULL, 5),
(9012, '2026-11-10 21:05:00', 'Paid', 101, NULL, 6);

INSERT INTO TICKET (TicketID, TicketPrice, TicketStatus, EventID, SeatID, OrderID) VALUES
(1,  120.00, 'Active', 101, 1,  9001),
(2,  120.00, 'Active', 101, 2,  9001),
(3,   80.00, 'Active', 101, 5,  9002),
(4,   80.00, 'Active', 101, 6,  9003),
(5,  100.00, 'Active', 103, 1,  9004),
(6,  100.00, 'Active', 103, 2,  9004),
(7,  100.00, 'Active', 103, 3,  9004),
(8,   60.00, 'Active', 103, 5,  9005),
(9,   60.00, 'Active', 103, 6,  9005),
(10,  60.00, 'Active', 103, 7,  9005),
(11, 100.00, 'Active', 103, 4,  9006),
(12, 300.00, 'Active', 102, 8,  9007),
(13, 300.00, 'Active', 102, 9,  9007),
(14, 150.00, 'Active', 102, 10, 9008),
(15,  90.00, 'Active', 105, 8,  9009),
(16,  90.00, 'Active', 105, 9,  9009),
(17,  50.00, 'Active', 105, 10, 9010),
(18, 150.00, 'Active', 102, 11, 9011),
(19, 120.00, 'Active', 101, 3,  9012);

INSERT INTO PAYMENT (PaymentID, Amount, Method, PayStatus, PaidAt, OrderID) VALUES
(1,  240.00, 'Credit Card', 'Completed', '2026-10-05 10:01:00', 9001),
(2,   80.00, 'PayPal',      'Completed', '2026-10-12 20:06:00', 9002),
(3,   80.00, 'Debit Card',  'Completed', '2026-10-20 15:01:00', 9003),
(4,  300.00, 'Credit Card', 'Completed', '2026-09-15 11:01:00', 9004),
(5,  180.00, 'Credit Card', 'Completed', '2026-10-02 12:06:00', 9005),
(6,  100.00, 'PayPal',      'Completed', '2026-10-08 09:01:00', 9006),
(7,  600.00, 'Credit Card', 'Completed', '2026-11-02 09:36:00', 9007),
(8,  150.00, 'Debit Card',  'Completed', '2026-11-05 13:01:00', 9008),
(9,  180.00, 'Credit Card', 'Completed', '2026-10-25 18:06:00', 9009),
(10,  50.00, 'PayPal',      'Completed', '2026-10-28 19:01:00', 9010),
(11, 150.00, 'Credit Card', 'Completed', '2026-11-06 14:06:00', 9011),
(12, 120.00, 'Debit Card',  'Completed', '2026-11-10 21:06:00', 9012);

UPDATE ORDERS SET OrderStatus = 'Refunded' WHERE OrderID IN (9003, 9011);
UPDATE TICKET SET TicketStatus = 'Refunded' WHERE OrderID IN (9003, 9011);

UPDATE EVENT SET Status = 'Cancelled', CancelledAt = '2026-11-15 12:00:00' WHERE EventID = 105;
UPDATE ORDERS SET OrderStatus = 'Refunded' WHERE EventID = 105;
UPDATE TICKET SET TicketStatus = 'Refunded' WHERE EventID = 105;

INSERT INTO REFUND (RefundID, RefundType, RefundAmount, RefundStatus, RequestedAt, OrderID, ProcessedBy, ProcessedAt) VALUES
(1, 'Customer',  80.00,  'Approved', '2026-10-22 10:00:00', 9003, 2,    '2026-10-23 09:00:00'),
(2, 'Customer',  150.00, 'Approved', '2026-11-08 16:00:00', 9011, 2,    '2026-11-09 10:00:00'),
(3, 'Automatic', 180.00, 'Approved', '2026-11-15 12:00:00', 9009, 1,    '2026-11-15 12:00:00'),
(4, 'Automatic', 50.00,  'Approved', '2026-11-15 12:00:00', 9010, 1,    '2026-11-15 12:00:00'),
(5, 'Customer',  80.00,  'Pending',  '2026-11-20 08:30:00', 9002, NULL, NULL),
(6, 'Customer',  150.00, 'Pending',  '2026-11-21 19:00:00', 9008, NULL, NULL),
(7, 'Customer',  240.00, 'Rejected', '2026-11-01 11:00:00', 9001, 3,    '2026-11-02 09:00:00');

INSERT INTO CANCELLATION_REQUEST (RequestID, Reason, Status, RequestedAt, EventID, OrganizerID, DecidedBy, DecidedAt) VALUES
(1, 'Lead orchestra unavailable due to a touring conflict', 'Approved', '2026-11-12 09:00:00', 105, 301, 1,    '2026-11-15 12:00:00'),
(2, 'Ticket sales lower than expected',                     'Rejected', '2026-11-05 10:00:00', 101, 301, 1,    '2026-11-06 09:00:00'),
(3, 'Keynote speaker has a scheduling conflict',            'Pending',  '2026-11-20 14:00:00', 102, 302, NULL, NULL),
(4, 'Venue air-conditioning maintenance',                   'Pending',  '2026-11-21 11:00:00', 104, 303, NULL, NULL),
(5, 'Band member illness',                                  'Rejected', '2026-10-20 08:00:00', 103, 301, 2,    '2026-10-21 10:00:00'),
(6, 'Considering a larger venue',                           'Rejected', '2026-11-01 15:00:00', 102, 302, 2,    '2026-11-02 09:00:00'),
(7, 'Performer travel delay',                               'Rejected', '2026-11-10 13:00:00', 104, 303, 3,    '2026-11-11 10:00:00');

INSERT INTO SEAT_HOLD (HoldID, HeldAt, ExpiresAt, EventID, SeatID, UserID, GuestID) VALUES
(1, '2026-11-20 10:00:00', '2026-11-20 10:10:00', 101, 6,  5007, NULL),
(2, '2026-11-21 14:00:00', '2026-11-21 14:10:00', 102, 11, 5006, NULL),
(3, '2026-11-22 09:00:00', '2026-11-22 09:10:00', 101, 4,  5002, NULL),
(4, '2026-11-22 11:30:00', '2026-11-22 11:40:00', 104, 12, 5003, NULL),
(5, '2026-11-22 20:00:00', '2026-11-22 20:10:00', 101, 6,  5004, NULL),
(6, '2026-11-23 18:00:00', '2026-11-23 18:10:00', 101, 7,  5006, NULL),
(7, '2026-11-23 18:05:00', '2026-11-23 18:15:00', 104, 12, NULL, 7);

UPDATE EVENT_SEAT_INVENTORY SET SeatStatus = 'Held'
 WHERE (EventID, SeatID) IN ((101, 7), (104, 12));
