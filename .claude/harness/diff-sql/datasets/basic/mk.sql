COPY (
 SELECT * FROM (VALUES
  (1, 5,    1.5,   'hello',  DATE '2024-01-31', TIMESTAMP '2024-01-31 09:30:00', true,  'Straße'),
  (2, -3,   NULL,  'World',  DATE '1969-12-31', TIMESTAMP '1969-12-31 23:59:59', false, 'ÀÉÎ'),
  (3, NULL, 'NaN'::DOUBLE, 'a_b%c', NULL, NULL, NULL, ' pad '),
  (4, 0,    'inf'::DOUBLE, '', DATE '2000-02-29', TIMESTAMP '2000-02-29 00:00:00', true, 'x'),
  (5, 9223372036854775807, -0.0, NULL, DATE '2024-03-10', TIMESTAMP '2024-03-10 02:30:00', false, 'İi'),
  (6, 7,    2.5,   'Hello',  DATE '2024-12-31', TIMESTAMP '2024-12-31 23:59:59', true, 'ǅ')
 ) t(id, n, f, s, d, ts, b, u)
) TO 'data.parquet' (FORMAT parquet);
