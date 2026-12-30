INSERT INTO dim_city (city_name, state_name, latitude, longitude)
VALUES
('Berlin', 'Berlin', 52.5200, 13.4050),
('Bremen', 'Bremen', 53.0793, 8.8017),
('Hamburg', 'Hamburg', 53.5511, 9.9937),
('Wiesbaden', 'Hesse', 50.0782, 8.2398),
('Schwerin', 'Mecklenburg-Vorpommern', 53.6355, 11.4012),
('Hannover', 'Lower Saxony', 52.3759, 9.7320),
('Düsseldorf', 'North Rhine-Westphalia', 51.2277, 6.7735),
('Mainz', 'Rhineland-Palatinate', 49.9929, 8.2473),
('Saarbrücken', 'Saarland', 49.2402, 6.9969),
('Stuttgart', 'Baden-Württemberg', 48.7758, 9.1829),
('Munich', 'Bavaria', 48.1351, 11.5820),
('Dresden', 'Saxony', 51.0504, 13.7373),
('Magdeburg', 'Saxony-Anhalt', 52.1205, 11.6276),
('Potsdam', 'Brandenburg', 52.3906, 13.0645),
('Erfurt', 'Thuringia', 50.9848, 11.0299),
('Kiel', 'Schleswig-Holstein', 54.3233, 10.1228)
ON CONFLICT (city_name) DO NOTHING;