-- STEP 2 of 2 (pgAdmin backup route). Also read by the app on start-up, so it is safe to run again.
-- Run INSIDE the "student_calculator" database. It never deletes or overwrites saved settings.

-- One row of owner-editable settings (the VAT rate is NOT hard-coded in the app).
CREATE TABLE IF NOT EXISTS app_settings (
    id               integer PRIMARY KEY CHECK (id = 1),
    vat_rate         numeric(5,2) NOT NULL CHECK (vat_rate >= 0 AND vat_rate <= 100),
    currency_symbol  text NOT NULL CHECK (char_length(currency_symbol) BETWEEN 1 AND 5),
    home_currency    text NOT NULL DEFAULT 'ZAR' CHECK (home_currency ~ '^[A-Z]{3}$'),
    updated_at       timestamptz NOT NULL DEFAULT now()
);

-- Upgrades a database made by Phase 1 (does nothing on a new one).
ALTER TABLE app_settings ADD COLUMN IF NOT EXISTS home_currency text NOT NULL DEFAULT 'ZAR'
    CHECK (home_currency ~ '^[A-Z]{3}$');

INSERT INTO app_settings (id, vat_rate, currency_symbol) VALUES (1, 15.00, 'R')
ON CONFLICT (id) DO NOTHING;

-- Live exchange rates: a saved copy of the last real rates (units per 1 US dollar).
-- There are NO sample rates: the app fetches real ones online and saves them here.
CREATE TABLE IF NOT EXISTS currency_rates (
    code          text PRIMARY KEY CHECK (code ~ '^[A-Z]{3}$'),
    rate_per_usd  numeric(28,10) NOT NULL CHECK (rate_per_usd > 0)
);

CREATE TABLE IF NOT EXISTS rates_meta (
    id                   integer PRIMARY KEY CHECK (id = 1),
    source               text NOT NULL,
    provider_updated_at  timestamptz,
    fetched_at           timestamptz NOT NULL
);

-- The list of calculators shown on the home screen (is_active = false shows "Soon").
CREATE TABLE IF NOT EXISTS topics (
    slug         text PRIMARY KEY CHECK (slug ~ '^[a-z0-9-]+$'),
    grp          text NOT NULL,
    grp_order    integer NOT NULL,
    sort_order   integer NOT NULL,
    title        text NOT NULL,
    description  text NOT NULL DEFAULT '',
    is_active    boolean NOT NULL DEFAULT false
);

INSERT INTO topics (slug, grp, grp_order, sort_order, title, description, is_active) VALUES
 ('basic',                'Everyday',   1,  1, 'Basic calculator',        'Add, subtract, multiply, divide',          true),
 ('scientific',           'Everyday',   1,  2, 'Scientific calculator',   'Trig, logs, powers, roots and more',       true),
 ('units',                'Everyday',   1,  3, 'Unit converter',          'Length, mass, temperature and more',       true),
 ('currency',             'Everyday',   1,  4, 'Currency converter',      'Live exchange rates',                      true),
 ('vat',                  'Accounting', 2,  1, 'VAT calculator',          'Add or remove VAT, with working',          true),
 ('discounts',            'Accounting', 2,  2, 'Discounts',               'Savings and final price',                  true),
 ('markup-margin',        'Accounting', 2,  3, 'Mark-up and margin',      'Selling price and profit percentages',     true),
 ('profit',               'Accounting', 2,  4, 'Gross and net profit',    'Income statement style profit',            true),
 ('cost-of-sales',        'Accounting', 2,  5, 'Cost of sales',           'Opening stock, purchases, closing stock',  true),
 ('depreciation',         'Accounting', 2,  6, 'Depreciation',            'Straight-line and reducing balance',       true),
 ('ratios',               'Accounting', 2,  7, 'Ratios',                  'Liquidity and profitability ratios',       true),
 ('break-even',           'Accounting', 2,  8, 'Break-even analysis',     'Units and sales needed to break even',     true),
 ('inventory',            'Accounting', 2,  9, 'Inventory valuation',     'FIFO and weighted average',                true),
 ('simple-interest',      'Finance',    3,  1, 'Simple interest',         'Interest on the original amount',          true),
 ('compound-interest',    'Finance',    3,  2, 'Compound interest',       'Interest that earns interest',             true),
 ('loans',                'Finance',    3,  3, 'Loans',                   'Monthly instalment and repayment table',   true),
 ('trigonometry',         'Maths',      4,  1, 'Trigonometry',            'sin, cos and tan',                         true),
 ('logarithms',           'Maths',      4,  2, 'Logarithms',              'log and ln',                               true),
 ('powers-roots',         'Maths',      4,  3, 'Powers and roots',        'Exponents, roots and surds',               true),
 ('fractions',            'Maths',      4,  4, 'Fractions',               'Add, simplify, convert',                   true),
 ('algebra',              'Maths',      4,  5, 'Algebraic calculations',  'Expand, simplify and factorise',           true),
 ('linear-equations',     'Maths',      4,  6, 'Linear equations',        'Solve for x step by step',                 true),
 ('quadratic-equations',  'Maths',      4,  7, 'Quadratic equations',     'Discriminant and roots',                   true),
 ('simultaneous',         'Maths',      4,  8, 'Simultaneous equations',  'Solve two or three equations',             true),
 ('statistics',           'Maths',      4,  9, 'Statistics',              'Mean, median, mode, deviation',            true),
 ('complex-numbers',      'Maths',      4, 10, 'Complex numbers',         'Add, multiply, modulus',                   true),
 ('functions',            'Maths',      4, 11, 'Functions',               'Evaluate and tabulate f(x)',               true),
 ('coordinate-geometry',  'Maths',      4, 12, 'Coordinate geometry',     'Distance, midpoint, gradient, lines',      true),
 ('graphing',             'Maths',      4, 13, 'Graph plotting',          'Plot functions on a graph',                true)
ON CONFLICT (slug) DO UPDATE SET
    grp = EXCLUDED.grp, grp_order = EXCLUDED.grp_order, sort_order = EXCLUDED.sort_order,
    title = EXCLUDED.title, description = EXCLUDED.description, is_active = EXCLUDED.is_active;

SELECT 'Setup complete' AS status,
       (SELECT vat_rate FROM app_settings WHERE id = 1) AS default_vat_rate,
       (SELECT home_currency FROM app_settings WHERE id = 1) AS home_currency,
       (SELECT count(*) FROM topics)                    AS topics,
       (SELECT count(*) FROM topics WHERE is_active)    AS topics_live;
