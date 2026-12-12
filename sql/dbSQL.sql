USE tickethub;

-- 8. "List all event cancellation requests that are still pending, along with the event name, organizer name, and the reason given."
SELECT C.RequestID, E.EventName, A.Name AS OrganizerName, C.Reason
FROM CANCELLATION_REQUEST C
JOIN EVENT E   ON C.EventID = E.EventID
JOIN ACCOUNT A ON C.OrganizerID = A.AccountID
WHERE C.Status = 'Pending'
ORDER BY C.RequestID;
/*
+-----------+----------------------------+---------------+-------------------------------------------+
| RequestID | EventName                  | OrganizerName | Reason                                    |
+-----------+----------------------------+---------------+-------------------------------------------+
|         3 | Silicon Valley Tech Summit | Irene Patel   | Keynote speaker has a scheduling conflict |
|         4 | Comedy Hour                | Jack Moore    | Venue air-conditioning maintenance        |
+-----------+----------------------------+---------------+-------------------------------------------+
*/

-- 9. "How many seats are still available for Event ID 101, grouped by section?"
SELECT S.SectionName, COUNT(I.SeatID) AS AvailableSeats
FROM EVENT_SEAT_INVENTORY I
JOIN SEAT S ON I.SeatID = S.SeatID
WHERE I.EventID = 101 AND I.SeatStatus = 'Available'
GROUP BY S.SectionName
ORDER BY S.SectionName;
/*
+-------------+----------------+
| SectionName | AvailableSeats |
+-------------+----------------+
| A           |              1 |
| B           |              1 |
+-------------+----------------+
*/

-- 11. "What is the total revenue for each venue this quarter, excluding refunded orders?" (venues with at least $500)
SELECT V.VenueID, V.VenueName, SUM(P.Amount) AS TotalRevenue
FROM ORDERS O
JOIN PAYMENT P ON O.OrderID = P.OrderID
JOIN EVENT E   ON O.EventID = E.EventID
JOIN VENUE V   ON E.VenueID = V.VenueID
WHERE O.OrderStatus = 'Paid'
  AND O.OrderTime >= '2026-10-01' AND O.OrderTime < '2027-01-01'
GROUP BY V.VenueID, V.VenueName
HAVING SUM(P.Amount) >= 500
ORDER BY TotalRevenue DESC;
/*
+---------+---------------------------+--------------+
| VenueID | VenueName                 | TotalRevenue |
+---------+---------------------------+--------------+
|       2 | Bayview Convention Center |       750.00 |
|       1 | Downtown Music Hall       |       720.00 |
+---------+---------------------------+--------------+
*/

-- 12. "Find the top 5 events by number of tickets sold in 2026, along with their venue names." (at least 4 tickets)
SELECT E.EventID, E.EventName, V.VenueName, COUNT(T.TicketID) AS TicketsSold
FROM TICKET T
JOIN EVENT E ON T.EventID = E.EventID
JOIN VENUE V ON E.VenueID = V.VenueID
WHERE T.TicketStatus = 'Active'
  AND E.StartTime >= '2026-01-01' AND E.StartTime < '2027-01-01'
GROUP BY E.EventID, E.EventName, V.VenueName
HAVING COUNT(T.TicketID) >= 4
ORDER BY TicketsSold DESC
LIMIT 5;
/*
+---------+------------------+---------------------+-------------+
| EventID | EventName        | VenueName           | TicketsSold |
+---------+------------------+---------------------+-------------+
|     103 | Winter Rock Fest | Downtown Music Hall |           7 |
|     101 | Bay Jazz Night   | Downtown Music Hall |           4 |
+---------+------------------+---------------------+-------------+
*/

-- 15. "Show events where the refund rate is higher than 10% of tickets sold."
SELECT E.EventID, E.EventName, A.TotalCnt, R.RefCnt,
       ROUND(R.RefCnt / A.TotalCnt, 2) AS RefundRate
FROM EVENT E
JOIN (SELECT EventID, COUNT(*) AS TotalCnt
        FROM TICKET
       GROUP BY EventID) A ON E.EventID = A.EventID
JOIN (SELECT EventID, COUNT(*) AS RefCnt
        FROM TICKET
       WHERE TicketStatus = 'Refunded'
       GROUP BY EventID) R ON E.EventID = R.EventID
WHERE R.RefCnt > 0.1 * A.TotalCnt
ORDER BY RefundRate DESC, E.EventID;
/*
+---------+----------------------------+----------+--------+------------+
| EventID | EventName                  | TotalCnt | RefCnt | RefundRate |
+---------+----------------------------+----------+--------+------------+
|     105 | Holiday Symphony           |        3 |      3 |       1.00 |
|     102 | Silicon Valley Tech Summit |        4 |      1 |       0.25 |
|     101 | Bay Jazz Night             |        5 |      1 |       0.20 |
+---------+----------------------------+----------+--------+------------+
*/

-- 20. "For Organizer ID 301, show each of their approved events with the number of tickets sold, total revenue (excluding refunded orders), and occupancy rate."
WITH SOLD AS (
    SELECT EventID, COUNT(*) AS SoldCnt
    FROM TICKET
    WHERE TicketStatus = 'Active'
    GROUP BY EventID
),
REV AS (
    SELECT O.EventID, SUM(P.Amount) AS Revenue
    FROM ORDERS O JOIN PAYMENT P ON O.OrderID = P.OrderID
    WHERE O.OrderStatus = 'Paid'
    GROUP BY O.EventID
)
SELECT E.EventID, E.EventName,
       COALESCE(S.SoldCnt, 0) AS TicketsSold,
       COALESCE(R.Revenue, 0) AS Revenue,
       ROUND(COALESCE(S.SoldCnt, 0) / fn_event_capacity(E.EventID), 4) AS OccupancyRate
FROM EVENT E
LEFT JOIN SOLD S ON E.EventID = S.EventID
LEFT JOIN REV  R ON E.EventID = R.EventID
WHERE E.OrganizerID = 301 AND E.Status IN ('Scheduled', 'Completed')
ORDER BY E.EventID;
/*
+---------+------------------+-------------+---------+---------------+
| EventID | EventName        | TicketsSold | Revenue | OccupancyRate |
+---------+------------------+-------------+---------+---------------+
|     101 | Bay Jazz Night   |           4 |  440.00 |        0.5714 |
|     103 | Winter Rock Fest |           7 |  580.00 |        1.0000 |
+---------+------------------+-------------+---------+---------------+
*/
