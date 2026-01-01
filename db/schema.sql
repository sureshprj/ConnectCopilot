/* ============================================================
   SessionBridge (PostgreSQL)
   - Multi-tenant schema
   - gateway_status: up/down/unknown
   - device_status : up/down/unknown
   - Raw passwords stored (as requested for now)

   Seed:
   - 2 tenants (as requested)
   - All other tables have >= 5 rows per tenant
   ============================================================ */

-- ---------- Clean drop (rerunnable) ----------
CREATE EXTENSION IF NOT EXISTS pgcrypto;
DROP TABLE IF EXISTS sessions CASCADE;
DROP TABLE IF EXISTS access_group_methods CASCADE;
DROP TABLE IF EXISTS access_group_members CASCADE;
DROP TABLE IF EXISTS access_groups CASCADE;

DROP TABLE IF EXISTS access_method_webapp CASCADE;
DROP TABLE IF EXISTS access_method_rdp CASCADE;
DROP TABLE IF EXISTS access_method_ssh CASCADE;
DROP TABLE IF EXISTS access_methods CASCADE;

DROP TABLE IF EXISTS devices CASCADE;
DROP TABLE IF EXISTS gateways CASCADE;
DROP TABLE IF EXISTS users CASCADE;
DROP TABLE IF EXISTS tenants CASCADE;

DROP TYPE IF EXISTS session_status CASCADE;
DROP TYPE IF EXISTS access_method_status CASCADE;
DROP TYPE IF EXISTS access_method_type CASCADE;
DROP TYPE IF EXISTS device_status CASCADE;
DROP TYPE IF EXISTS gateway_status CASCADE;
DROP TYPE IF EXISTS user_status CASCADE;
DROP TYPE IF EXISTS user_role CASCADE;

-- ---------- Enums ----------
CREATE TYPE user_role    AS ENUM ('admin', 'remote');
CREATE TYPE user_status  AS ENUM ('active', 'inactive', 'blocked');

CREATE TYPE gateway_status AS ENUM ('up', 'down', 'unknown');
CREATE TYPE device_status  AS ENUM ('up', 'down', 'unknown');

-- If you really want the typo "rdb", rename rdp -> rdb here and everywhere below.
CREATE TYPE access_method_type   AS ENUM ('ssh', 'rdp', 'webapp');
CREATE TYPE access_method_status AS ENUM ('enabled', 'disabled');

CREATE TYPE session_status AS ENUM ('active', 'ended', 'failed', 'terminated');

-- ---------- Tenants ----------
CREATE TABLE tenants (
  id          BIGSERIAL PRIMARY KEY,
  name        TEXT NOT NULL,
  slug        TEXT NOT NULL UNIQUE,
  is_active   BOOLEAN NOT NULL DEFAULT TRUE,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------- Users ----------
CREATE TABLE users (
  id          BIGSERIAL PRIMARY KEY,
  tenant_id   BIGINT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,

  email       TEXT NOT NULL,
  display_name TEXT,
  role        user_role NOT NULL,
  status      user_status NOT NULL DEFAULT 'active',

  password    TEXT NOT NULL, -- raw for now

  blocked_by_user_id BIGINT NULL,
  blocked_at         TIMESTAMPTZ NULL,
  block_reason       TEXT NULL,

  created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),

  UNIQUE (tenant_id, id),
  UNIQUE (tenant_id, email),

  CONSTRAINT ck_admin_not_blocked CHECK (NOT (role = 'admin' AND status = 'blocked')),
  CONSTRAINT ck_block_fields CHECK (
    status <> 'blocked'
    OR (blocked_at IS NOT NULL AND blocked_by_user_id IS NOT NULL)
  ),

  CONSTRAINT fk_blocked_by_same_tenant
    FOREIGN KEY (tenant_id, blocked_by_user_id)
    REFERENCES users(tenant_id, id)
);

CREATE INDEX idx_users_tenant_role_status ON users(tenant_id, role, status);

-- ---------- Gateways ----------
CREATE TABLE gateways (
  id          BIGSERIAL PRIMARY KEY,
  tenant_id   BIGINT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,

  name        TEXT NOT NULL,
  ip_address  INET NOT NULL,
  client_id   TEXT NOT NULL,
  status      gateway_status NOT NULL DEFAULT 'unknown',

  created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),

  UNIQUE (tenant_id, id),
  UNIQUE (tenant_id, client_id),
  UNIQUE (tenant_id, ip_address)
);

CREATE INDEX idx_gateways_tenant_status ON gateways(tenant_id, status);

-- ---------- Devices ----------
CREATE TABLE devices (
  id          BIGSERIAL PRIMARY KEY,
  tenant_id   BIGINT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,

  gateway_id  BIGINT NOT NULL,
  name        TEXT NOT NULL,
  ip_address  INET,
  status      device_status NOT NULL DEFAULT 'unknown',

  created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),

  UNIQUE (tenant_id, id),
  UNIQUE (tenant_id, gateway_id, name),

  CONSTRAINT fk_devices_gateway_same_tenant
    FOREIGN KEY (tenant_id, gateway_id)
    REFERENCES gateways(tenant_id, id)
    ON DELETE CASCADE
);

CREATE INDEX idx_devices_tenant_gateway ON devices(tenant_id, gateway_id);

-- ---------- Access Methods ----------
CREATE TABLE access_methods (
  id          BIGSERIAL PRIMARY KEY,
  tenant_id   BIGINT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,

  device_id   BIGINT NOT NULL,
  name        TEXT NOT NULL,
  type        access_method_type NOT NULL,   -- ssh/rdp/webapp
  status      access_method_status NOT NULL DEFAULT 'enabled',

  created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),

  UNIQUE (tenant_id, id),
  UNIQUE (tenant_id, device_id, name),

  CONSTRAINT fk_access_methods_device_same_tenant
    FOREIGN KEY (tenant_id, device_id)
    REFERENCES devices(tenant_id, id)
    ON DELETE CASCADE
);

CREATE INDEX idx_access_methods_tenant_device ON access_methods(tenant_id, device_id);
CREATE INDEX idx_access_methods_tenant_type   ON access_methods(tenant_id, type);

-- ---------- Method details (raw passwords) ----------
CREATE TABLE access_method_ssh (
  tenant_id         BIGINT NOT NULL,
  access_method_id  BIGINT NOT NULL,
  username          TEXT NOT NULL,
  password          TEXT NOT NULL,
  PRIMARY KEY (tenant_id, access_method_id),
  CONSTRAINT fk_ssh_method_same_tenant
    FOREIGN KEY (tenant_id, access_method_id)
    REFERENCES access_methods(tenant_id, id)
    ON DELETE CASCADE
);

CREATE TABLE access_method_rdp (
  tenant_id         BIGINT NOT NULL,
  access_method_id  BIGINT NOT NULL,
  port              INT NOT NULL DEFAULT 3389,
  username          TEXT NOT NULL,
  password          TEXT NOT NULL,
  PRIMARY KEY (tenant_id, access_method_id),
  CONSTRAINT fk_rdp_method_same_tenant
    FOREIGN KEY (tenant_id, access_method_id)
    REFERENCES access_methods(tenant_id, id)
    ON DELETE CASCADE
);

CREATE TABLE access_method_webapp (
  tenant_id         BIGINT NOT NULL,
  access_method_id  BIGINT NOT NULL,
  path              TEXT NOT NULL,
  PRIMARY KEY (tenant_id, access_method_id),
  CONSTRAINT fk_webapp_method_same_tenant
    FOREIGN KEY (tenant_id, access_method_id)
    REFERENCES access_methods(tenant_id, id)
    ON DELETE CASCADE
);

-- ---------- Access Groups ----------
CREATE TABLE access_groups (
  id          BIGSERIAL PRIMARY KEY,
  tenant_id   BIGINT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,

  name        TEXT NOT NULL,
  description TEXT,
  is_active   BOOLEAN NOT NULL DEFAULT TRUE,

  created_by  BIGINT NOT NULL,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),

  UNIQUE (tenant_id, id),
  UNIQUE (tenant_id, name),

  CONSTRAINT fk_access_groups_created_by_same_tenant
    FOREIGN KEY (tenant_id, created_by)
    REFERENCES users(tenant_id, id)
);

CREATE TABLE access_group_members (
  tenant_id        BIGINT NOT NULL,
  access_group_id  BIGINT NOT NULL,
  user_id          BIGINT NOT NULL,
  added_by         BIGINT NOT NULL,
  added_at         TIMESTAMPTZ NOT NULL DEFAULT now(),

  PRIMARY KEY (tenant_id, access_group_id, user_id),

  CONSTRAINT fk_group_members_group_same_tenant
    FOREIGN KEY (tenant_id, access_group_id)
    REFERENCES access_groups(tenant_id, id)
    ON DELETE CASCADE,

  CONSTRAINT fk_group_members_user_same_tenant
    FOREIGN KEY (tenant_id, user_id)
    REFERENCES users(tenant_id, id)
    ON DELETE CASCADE,

  CONSTRAINT fk_group_members_added_by_same_tenant
    FOREIGN KEY (tenant_id, added_by)
    REFERENCES users(tenant_id, id)
);

CREATE INDEX idx_group_members_user ON access_group_members(tenant_id, user_id);

CREATE TABLE access_group_methods (
  tenant_id         BIGINT NOT NULL,
  access_group_id   BIGINT NOT NULL,
  access_method_id  BIGINT NOT NULL,
  added_by          BIGINT NOT NULL,
  added_at          TIMESTAMPTZ NOT NULL DEFAULT now(),

  PRIMARY KEY (tenant_id, access_group_id, access_method_id),

  CONSTRAINT fk_group_methods_group_same_tenant
    FOREIGN KEY (tenant_id, access_group_id)
    REFERENCES access_groups(tenant_id, id)
    ON DELETE CASCADE,

  CONSTRAINT fk_group_methods_method_same_tenant
    FOREIGN KEY (tenant_id, access_method_id)
    REFERENCES access_methods(tenant_id, id)
    ON DELETE CASCADE,

  CONSTRAINT fk_group_methods_added_by_same_tenant
    FOREIGN KEY (tenant_id, added_by)
    REFERENCES users(tenant_id, id)
);

CREATE INDEX idx_group_methods_method ON access_group_methods(tenant_id, access_method_id);

-- ---------- Sessions ----------
CREATE TABLE sessions (
  id               BIGSERIAL PRIMARY KEY,
  tenant_id         BIGINT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,

  user_id           BIGINT NOT NULL,
  access_group_id   BIGINT NOT NULL,
  access_method_id  BIGINT NOT NULL,

  status            session_status NOT NULL DEFAULT 'active',
  started_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
  ended_at          TIMESTAMPTZ NULL,
  session_duration  INTERVAL GENERATED ALWAYS AS (ended_at - started_at) STORED,

  started_from_ip   INET,
  user_agent        TEXT,
  termination_reason TEXT,

  CONSTRAINT ck_session_endtime CHECK (
    (status = 'active' AND ended_at IS NULL)
    OR (status <> 'active' AND ended_at IS NOT NULL)
  ),

  CONSTRAINT fk_sessions_user_same_tenant
    FOREIGN KEY (tenant_id, user_id)
    REFERENCES users(tenant_id, id),

  CONSTRAINT fk_sessions_group_same_tenant
    FOREIGN KEY (tenant_id, access_group_id)
    REFERENCES access_groups(tenant_id, id),

  CONSTRAINT fk_sessions_method_same_tenant
    FOREIGN KEY (tenant_id, access_method_id)
    REFERENCES access_methods(tenant_id, id)
);

CREATE INDEX idx_sessions_tenant_status_started ON sessions(tenant_id, status, started_at DESC);
CREATE INDEX idx_sessions_tenant_user_started   ON sessions(tenant_id, user_id, started_at DESC);

-- ============================================================
-- Seed Data
-- Tenants: 2 (as requested)
-- All other tables: >= 5 rows PER tenant
-- ============================================================

-- ---------- Tenants (2) ----------
INSERT INTO tenants (id, name, slug) VALUES
  (10001, 'Acme Industries', 'acme'),
  (10002, 'Globex Corporation', 'globex');

-- ---------- Users (>= 5 per tenant) ----------
-- Tenant 1: admin + 5 remotes
INSERT INTO users (id, tenant_id, email, display_name, role, status, password, blocked_by_user_id, blocked_at, block_reason)
VALUES
  (20001, 10001, 'admin@acme.com', 'Acme Admin', 'admin',  'active',   'Admin@123', NULL, NULL, NULL),
  (20002, 10001, 'alice@acme.com', 'Alice',     'remote', 'active',   'Alice@123', NULL, NULL, NULL),
  (20003, 10001, 'bob@acme.com',   'Bob',       'remote', 'active',   'Bob@123',   NULL, NULL, NULL),
  (20004, 10001, 'carol@acme.com', 'Carol',     'remote', 'inactive', 'Carol@123', NULL, NULL, NULL),
  (20005, 10001, 'dave@acme.com',  'Dave',      'remote', 'blocked',  'Dave@123',  20001, now() - interval '7 days', 'Policy violation'),
  (20006, 10001, 'erin@acme.com',  'Erin',      'remote', 'active',   'Erin@123',  NULL, NULL, NULL);

-- Tenant 2: admin + 5 remotes
INSERT INTO users (id, tenant_id, email, display_name, role, status, password, blocked_by_user_id, blocked_at, block_reason)
VALUES
  (20007, 10002, 'admin@globex.com', 'Globex Admin', 'admin',  'active',   'Admin@123', NULL, NULL, NULL),
  (20008, 10002, 'alex@globex.com',  'Alex',        'remote', 'active',   'Alex@123',  NULL, NULL, NULL),
  (20009, 10002, 'bina@globex.com',  'Bina',        'remote', 'active',   'Bina@123',  NULL, NULL, NULL),
  (20010, 10002, 'chen@globex.com',  'Chen',        'remote', 'inactive', 'Chen@123',  NULL, NULL, NULL),
  (20011, 10002, 'divya@globex.com', 'Divya',       'remote', 'blocked',  'Divya@123', 20007, now() - interval '3 days', 'Suspicious activity'),
  (20012, 10002, 'ezra@globex.com',  'Ezra',        'remote', 'active',   'Ezra@123',  NULL, NULL, NULL);

-- ---------- Gateways (5 per tenant) ----------
INSERT INTO gateways (id, tenant_id, name, ip_address, client_id, status) VALUES
  (30001, 10001, 'ACME-GW-01', '10.10.1.10', 'ACME-GW-001', 'up'),
  (30002, 10001, 'ACME-GW-02', '10.10.1.11', 'ACME-GW-002', 'down'),
  (30003, 10001, 'ACME-GW-03', '10.10.1.12', 'ACME-GW-003', 'unknown'),
  (30004, 10001, 'ACME-GW-04', '10.10.1.13', 'ACME-GW-004', 'up'),
  (30005, 10001, 'ACME-GW-05', '10.10.1.14', 'ACME-GW-005', 'up'),

  (30006, 10002, 'GLOBEX-GW-01', '10.20.1.10', 'GLOBEX-GW-001', 'up'),
  (30007, 10002, 'GLOBEX-GW-02', '10.20.1.11', 'GLOBEX-GW-002', 'unknown'),
  (30008, 10002, 'GLOBEX-GW-03', '10.20.1.12', 'GLOBEX-GW-003', 'down'),
  (30009, 10002, 'GLOBEX-GW-04', '10.20.1.13', 'GLOBEX-GW-004', 'up'),
  (30010, 10002, 'GLOBEX-GW-05', '10.20.1.14', 'GLOBEX-GW-005', 'up');

-- ---------- Devices (5 per tenant) ----------
INSERT INTO devices (id, tenant_id, gateway_id, name, ip_address, status) VALUES
  (40001, 10001, 30001, 'ACME-DEV-01', '10.10.2.101', 'up'),
  (40002, 10001, 30002, 'ACME-DEV-02', '10.10.2.102', 'down'),
  (40003, 10001, 30003, 'ACME-DEV-03', '10.10.2.103', 'unknown'),
  (40004, 10001, 30004, 'ACME-DEV-04', '10.10.2.104', 'up'),
  (40005, 10001, 30005, 'ACME-DEV-05', '10.10.2.105', 'up'),

  (40006, 10002, 30006, 'GLOBEX-DEV-01', '10.20.2.101', 'up'),
  (40007, 10002, 30007, 'GLOBEX-DEV-02', '10.20.2.102', 'unknown'),
  (40008, 10002, 30008, 'GLOBEX-DEV-03', '10.20.2.103', 'down'),
  (40009, 10002, 30009, 'GLOBEX-DEV-04', '10.20.2.104', 'up'),
  (40010, 10002, 30010, 'GLOBEX-DEV-05', '10.20.2.105', 'up');

-- ---------- Access Methods (3 per device => 15 per tenant) ----------
-- Tenant 1 (devices 40001..40005 => methods 50001..50015)
INSERT INTO access_methods (id, tenant_id, device_id, name, type, status) VALUES
  (50001, 10001, 40001, 'SSH',    'ssh',    'enabled'),
  (50002, 10001, 40001, 'RDP',    'rdp',    'enabled'),
  (50003, 10001, 40001, 'WebApp', 'webapp', 'enabled'),

  (50004, 10001, 40002, 'SSH',    'ssh',    'enabled'),
  (50005, 10001, 40002, 'RDP',    'rdp',    'disabled'),
  (50006, 10001, 40002, 'WebApp', 'webapp', 'enabled'),

  (50007, 10001, 40003, 'SSH',    'ssh',    'enabled'),
  (50008, 10001, 40003, 'RDP',    'rdp',    'enabled'),
  (50009, 10001, 40003, 'WebApp', 'webapp', 'disabled'),

  (50010, 10001, 40004, 'SSH',    'ssh',    'enabled'),
  (50011, 10001, 40004, 'RDP',    'rdp',    'enabled'),
  (50012, 10001, 40004, 'WebApp', 'webapp', 'enabled'),

  (50013, 10001, 40005, 'SSH',    'ssh',    'enabled'),
  (50014, 10001, 40005, 'RDP',    'rdp',    'enabled'),
  (50015, 10001, 40005, 'WebApp', 'webapp', 'enabled');

-- Tenant 2 (devices 40006..40010 => methods 50016..50030)
INSERT INTO access_methods (id, tenant_id, device_id, name, type, status) VALUES
  (50016, 10002, 40006, 'SSH',    'ssh',    'enabled'),
  (50017, 10002, 40006, 'RDP',    'rdp',    'enabled'),
  (50018, 10002, 40006, 'WebApp', 'webapp', 'enabled'),

  (50019, 10002, 40007, 'SSH',    'ssh',    'enabled'),
  (50020, 10002, 40007, 'RDP',    'rdp',    'enabled'),
  (50021, 10002, 40007, 'WebApp', 'webapp', 'disabled'),

  (50022, 10002, 40008, 'SSH',    'ssh',    'enabled'),
  (50023, 10002, 40008, 'RDP',    'rdp',    'disabled'),
  (50024, 10002, 40008, 'WebApp', 'webapp', 'enabled'),

  (50025, 10002, 40009, 'SSH',    'ssh',    'enabled'),
  (50026, 10002, 40009, 'RDP',    'rdp',    'enabled'),
  (50027, 10002, 40009, 'WebApp', 'webapp', 'enabled'),

  (50028, 10002, 40010, 'SSH',    'ssh',    'enabled'),
  (50029, 10002, 40010, 'RDP',    'rdp',    'enabled'),
  (50030, 10002, 40010, 'WebApp', 'webapp', 'enabled');

-- ---------- Method detail rows (>= 5 per tenant per table) ----------
-- SSH details (5 per tenant)
INSERT INTO access_method_ssh (tenant_id, access_method_id, username, password) VALUES
  (10001, 50001, 'acme_ssh_01', 'sshPass01'),
  (10001, 50004, 'acme_ssh_02', 'sshPass02'),
  (10001, 50007, 'acme_ssh_03', 'sshPass03'),
  (10001, 50010, 'acme_ssh_04', 'sshPass04'),
  (10001, 50013, 'acme_ssh_05', 'sshPass05'),

  (10002, 50016, 'globex_ssh_01', 'sshPass01'),
  (10002, 50019, 'globex_ssh_02', 'sshPass02'),
  (10002, 50022, 'globex_ssh_03', 'sshPass03'),
  (10002, 50025, 'globex_ssh_04', 'sshPass04'),
  (10002, 50028, 'globex_ssh_05', 'sshPass05');

-- RDP details (5 per tenant)
INSERT INTO access_method_rdp (tenant_id, access_method_id, port, username, password) VALUES
  (10001, 50002, 3389, 'acme_rdp_01', 'rdpPass01'),
  (10001, 50005, 3390, 'acme_rdp_02', 'rdpPass02'),
  (10001, 50008, 3389, 'acme_rdp_03', 'rdpPass03'),
  (10001, 50011, 3389, 'acme_rdp_04', 'rdpPass04'),
  (10001, 50014, 3389, 'acme_rdp_05', 'rdpPass05'),

  (10002, 50017, 3389, 'globex_rdp_01', 'rdpPass01'),
  (10002, 50020, 3389, 'globex_rdp_02', 'rdpPass02'),
  (10002, 50023, 3389, 'globex_rdp_03', 'rdpPass03'),
  (10002, 50026, 3389, 'globex_rdp_04', 'rdpPass04'),
  (10002, 50029, 3389, 'globex_rdp_05', 'rdpPass05');

-- Webapp details (5 per tenant)
INSERT INTO access_method_webapp (tenant_id, access_method_id, path) VALUES
  (10001, 50003, '/acme/app/dev01'),
  (10001, 50006, '/acme/app/dev02'),
  (10001, 50009, '/acme/app/dev03'),
  (10001, 50012, '/acme/app/dev04'),
  (10001, 50015, '/acme/app/dev05'),

  (10002, 50018, '/globex/app/dev01'),
  (10002, 50021, '/globex/app/dev02'),
  (10002, 50024, '/globex/app/dev03'),
  (10002, 50027, '/globex/app/dev04'),
  (10002, 50030, '/globex/app/dev05');

-- ---------- Access Groups (5 per tenant) ----------
INSERT INTO access_groups (id, tenant_id, name, description, created_by) VALUES
  (60001, 10001, 'ACME-OPS',     'Operations group',     20001),
  (60002, 10001, 'ACME-NET',     'Network access',       20001),
  (60003, 10001, 'ACME-DBA',     'DBA access',           20001),
  (60004, 10001, 'ACME-WEB',     'Web portals',          20001),
  (60005, 10001, 'ACME-ALL',     'All assets (tenant)',  20001),

  (60006, 10002, 'GLOBEX-OPS',   'Operations group',     20007),
  (60007, 10002, 'GLOBEX-NET',   'Network access',       20007),
  (60008, 10002, 'GLOBEX-DBA',   'DBA access',           20007),
  (60009, 10002, 'GLOBEX-WEB',   'Web portals',          20007),
  (60010, 10002, 'GLOBEX-ALL',   'All assets (tenant)',  20007);

-- ---------- Access Group Members (>= 5 per tenant) ----------
-- Tenant 1: use active remotes 20002,20003,20006
INSERT INTO access_group_members (tenant_id, access_group_id, user_id, added_by) VALUES
  (10001, 60001, 20002, 20001),
  (10001, 60001, 20003, 20001),

  (10001, 60002, 20002, 20001),
  (10001, 60003, 20003, 20001),
  (10001, 60004, 20006, 20001),

  (10001, 60005, 20002, 20001),
  (10001, 60005, 20003, 20001),
  (10001, 60005, 20006, 20001);

-- Tenant 2: use active remotes 20008,20009,20012
INSERT INTO access_group_members (tenant_id, access_group_id, user_id, added_by) VALUES
  (10002, 60006, 20008, 20007),
  (10002, 60006, 20009, 20007),

  (10002, 60007, 20008, 20007),
  (10002, 60008, 20009, 20007),
  (10002, 60009, 20012, 20007),

  (10002, 60010, 20008, 20007),
  (10002, 60010, 20009, 20007),
  (10002, 60010, 20012, 20007);

-- ---------- Access Group Methods (>= 5 per tenant) ----------
-- Tenant 1 mapping
-- Group 60001: first two devices (methods 50001..50006)
INSERT INTO access_group_methods (tenant_id, access_group_id, access_method_id, added_by)
SELECT 10001, 60001, m, 20001 FROM (VALUES (50001),(50002),(50003),(50004),(50005),(50006)) AS v(m);

-- Group 60002: device 40003 (methods 50007..50009)
INSERT INTO access_group_methods (tenant_id, access_group_id, access_method_id, added_by)
SELECT 10001, 60002, m, 20001 FROM (VALUES (50007),(50008),(50009)) AS v(m);

-- Group 60003: device 40004 (methods 50010..50012)
INSERT INTO access_group_methods (tenant_id, access_group_id, access_method_id, added_by)
SELECT 10001, 60003, m, 20001 FROM (VALUES (50010),(50011),(50012)) AS v(m);

-- Group 60004: device 40005 (methods 50013..50015)
INSERT INTO access_group_methods (tenant_id, access_group_id, access_method_id, added_by)
SELECT 10001, 60004, m, 20001 FROM (VALUES (50013),(50014),(50015)) AS v(m);

-- Group 60005: all tenant 1 methods
INSERT INTO access_group_methods (tenant_id, access_group_id, access_method_id, added_by)
SELECT 10001, 60005, m, 20001
FROM generate_series(50001, 50015) AS m;

-- Tenant 2 mapping
-- Group 60006: first two tenant 2 devices (methods 50016..50021)
INSERT INTO access_group_methods (tenant_id, access_group_id, access_method_id, added_by)
SELECT 10002, 60006, m, 20007 FROM (VALUES (50016),(50017),(50018),(50019),(50020),(50021)) AS v(m);

-- Group 60007: device 40008 (methods 50022..50024)
INSERT INTO access_group_methods (tenant_id, access_group_id, access_method_id, added_by)
SELECT 10002, 60007, m, 20007 FROM (VALUES (50022),(50023),(50024)) AS v(m);

-- Group 60008: device 40009 (methods 50025..50027)
INSERT INTO access_group_methods (tenant_id, access_group_id, access_method_id, added_by)
SELECT 10002, 60008, m, 20007 FROM (VALUES (50025),(50026),(50027)) AS v(m);

-- Group 60009: device 40010 (methods 50028..50030)
INSERT INTO access_group_methods (tenant_id, access_group_id, access_method_id, added_by)
SELECT 10002, 60009, m, 20007 FROM (VALUES (50028),(50029),(50030)) AS v(m);

-- Group 60010: all tenant 2 methods
INSERT INTO access_group_methods (tenant_id, access_group_id, access_method_id, added_by)
SELECT 10002, 60010, m, 20007
FROM generate_series(50016, 50030) AS m;

-- ---------- Sessions (>= 5 per tenant) ----------
-- Tenant 1 (users 20002,20003,20006; groups 60001..60005; methods 50001..50015)
INSERT INTO sessions (id, tenant_id, user_id, access_group_id, access_method_id, status, started_at, ended_at, started_from_ip, user_agent, termination_reason)
VALUES
  (70001, 10001, 20002, 60001, 50001, 'active',     now() - interval '10 minutes', NULL,                                   '103.21.45.10', 'Chrome', NULL),
  (70002, 10001, 20002, 60001, 50002, 'ended',      now() - interval '2 hours',    now() - interval '90 minutes',          '103.21.45.10', 'Chrome', NULL),
  (70003, 10001, 20003, 60002, 50007, 'terminated', now() - interval '5 hours',    now() - interval '4 hours 50 minutes',  '103.21.45.11', 'Firefox', 'Admin terminated'),
  (70004, 10001, 20006, 60005, 50015, 'failed',     now() - interval '1 day',      now() - interval '1 day' + interval '2 minutes', '103.21.45.12', 'Edge', 'Auth failed'),
  (70005, 10001, 20003, 60005, 50008, 'active',     now() - interval '25 minutes', NULL,                                   '103.21.45.11', 'Firefox', NULL);

-- Tenant 2 (users 20008,20009,20012; groups 60006..60010; methods 50016..50030)
INSERT INTO sessions (id, tenant_id, user_id, access_group_id, access_method_id, status, started_at, ended_at, started_from_ip, user_agent, termination_reason)
VALUES
  (70006, 10002, 20008, 60006, 50016, 'active',     now() - interval '12 minutes', NULL,                                   '49.36.120.20', 'Chrome', NULL),
  (70007, 10002, 20009, 60006, 50017, 'ended',      now() - interval '3 hours',    now() - interval '2 hours 40 minutes', '49.36.120.21', 'Chrome', NULL),
  (70008, 10002, 20012, 60007, 50022, 'ended',      now() - interval '6 hours',    now() - interval '5 hours 50 minutes', '49.36.120.22', 'Safari', NULL),
  (70009, 10002, 20008, 60010, 50029, 'terminated', now() - interval '2 days',     now() - interval '2 days' + interval '10 minutes', '49.36.120.20', 'Chrome', 'Timeout'),
  (70010, 10002, 20009, 60010, 50030, 'active',     now() - interval '5 minutes',  NULL,                                   '49.36.120.21', 'Chrome', NULL);

-- ---------- Fix sequences after explicit IDs ----------
SELECT setval(pg_get_serial_sequence('tenants','id'),      (SELECT max(id) FROM tenants));
SELECT setval(pg_get_serial_sequence('users','id'),        (SELECT max(id) FROM users));
SELECT setval(pg_get_serial_sequence('gateways','id'),     (SELECT max(id) FROM gateways));
SELECT setval(pg_get_serial_sequence('devices','id'),      (SELECT max(id) FROM devices));
SELECT setval(pg_get_serial_sequence('access_methods','id'), (SELECT max(id) FROM access_methods));
SELECT setval(pg_get_serial_sequence('access_groups','id'),  (SELECT max(id) FROM access_groups));
SELECT setval(pg_get_serial_sequence('sessions','id'),       (SELECT max(id) FROM sessions));

/* Quick sanity checks:
SELECT tenant_id, count(*) FROM users GROUP BY tenant_id;
SELECT tenant_id, count(*) FROM gateways GROUP BY tenant_id;
SELECT tenant_id, count(*) FROM sessions GROUP BY tenant_id;
*/
