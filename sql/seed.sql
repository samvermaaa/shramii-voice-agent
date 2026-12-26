-- Mock data. The phone numbers are not real.
-- 3 technicians x 4 slots = 12 places. 10 are booked, only two 16-18 places are free.
INSERT INTO technicians (id, name) VALUES (1, 'Ravi'), (2, 'Imran'), (3, 'Sunita');

INSERT INTO customers (id, name, phone, language) VALUES
    (1,  'Asha Mehta',     '+91-00000-00001', 'en'),
    (2,  'Vikram Rao',     '+91-00000-00002', 'en'),
    (3,  'Neha Kapoor',    '+91-00000-00003', 'en'),
    (4,  'Joseph Mathew',  '+91-00000-00004', 'en'),
    (5,  'Farah Khan',     '+91-00000-00005', 'en'),
    (6,  'Suresh Yadav',   '+91-00000-00006', 'hi'),
    (7,  'Priya Nair',     '+91-00000-00007', 'en'),
    (8,  'Karan Gill',     '+91-00000-00008', 'en'),
    (9,  'Sunil Sharma',   '+91-00000-00009', 'hi'),
    (10, 'Meena Joshi',    '+91-00000-00010', 'hi'),
    (11, 'Deepak Verma',   '+91-00000-00011', 'hi'),
    (12, 'Anita Das',      '+91-00000-00012', 'en'),
    (13, 'Rohit Bansal',   '+91-00000-00013', 'en'),
    (14, 'Kavita Pillai',  '+91-00000-00014', 'en');

INSERT INTO visits (id, customer_id, visit_date, appliance) VALUES
    (1,  1,  CURRENT_DATE + 1, 'washing machine'),
    (2,  2,  CURRENT_DATE + 1, 'refrigerator'),
    (3,  3,  CURRENT_DATE + 1, 'air conditioner'),
    (4,  4,  CURRENT_DATE + 1, 'microwave'),
    (5,  5,  CURRENT_DATE + 1, 'washing machine'),
    (6,  6,  CURRENT_DATE + 1, 'refrigerator'),
    (7,  7,  CURRENT_DATE + 1, 'water purifier'),
    (8,  8,  CURRENT_DATE + 1, 'air conditioner'),
    (9,  9,  CURRENT_DATE + 1, 'washing machine'),
    (10, 10, CURRENT_DATE + 1, 'geyser');

INSERT INTO final_schedule (visit_id, visit_date, technician_id, slot, reason)
SELECT v.id, v.visit_date, s.technician_id, s.slot, 'Original booking.'
FROM visits v
JOIN (VALUES
    (1, 1, '09-11'), (2, 2, '09-11'), (3, 3, '09-11'),
    (4, 1, '11-13'), (5, 2, '11-13'), (6, 3, '11-13'),
    (7, 1, '14-16'), (8, 2, '14-16'), (9, 3, '14-16'),
    (10, 1, '16-18')
) AS s (visit_id, technician_id, slot) ON s.visit_id = v.id;

INSERT INTO waiting_list (id, customer_id, appliance, preferred_slot, joined_at) VALUES
    (1, 11, 'refrigerator',    '09-11', now() - INTERVAL '5 hours'),
    (2, 12, 'microwave',       '14-16', now() - INTERVAL '4 hours'),
    (3, 13, 'washing machine', '09-11', now() - INTERVAL '3 hours'),
    (4, 14, 'air conditioner', 'any',   now() - INTERVAL '2 hours');

-- The ids above were typed by hand, so move the counters past them.
SELECT setval(pg_get_serial_sequence('customers', 'id'), 14),
       setval(pg_get_serial_sequence('visits', 'id'), 10),
       setval(pg_get_serial_sequence('technicians', 'id'), 3),
       setval(pg_get_serial_sequence('waiting_list', 'id'), 4);
