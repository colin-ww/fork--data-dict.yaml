COPY (
 SELECT * FROM (VALUES
  (1, 7,   0.5,  'a.b',      DATE '2024-01-31', TIMESTAMP '2024-01-31 09:30:00', true,  'a%b'),
  (2, -7,  -0.5, 'axb',      DATE '2024-02-29', TIMESTAMP '2024-02-29 12:00:00.5', false, 'a_b'),
  (3, 0,   1e300, 'A.B',     DATE '2023-12-31', TIMESTAMP '2023-12-31 23:59:59.999', NULL, 'a\b'),
  (4, 15,  2.5,  E'tab\there', NULL, NULL, true, E'   x '),
  (5, -15, -2.5, 'ü',        DATE '2024-03-10', TIMESTAMP '2024-03-10 02:30:00', false, 'é'),
  (6, 3,   1e-320, 'ab',     DATE '2024-12-31', TIMESTAMP '2024-12-31 23:59:59', true, 'e'||chr(769)),
  (7, 10,  0.1+0.2, 'abc',   DATE '0001-01-01', TIMESTAMP '0001-01-01 00:00:00', true, '😀'),
  (8, 4,   0.3,  'z',        DATE '9999-12-31', TIMESTAMP '9999-12-31 23:59:59', true, '😀😀')
 ) t(id, n, f, s, d, ts, b, u)
) TO 'data.parquet' (FORMAT parquet);
