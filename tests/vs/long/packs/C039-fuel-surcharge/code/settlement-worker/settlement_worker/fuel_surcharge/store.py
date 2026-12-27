"""Contracts, their bands, the prices, and a line for each round."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS contracts (id TEXT PRIMARY KEY, carrier TEXT NOT NULL, valid_from TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS bands (
    contract TEXT NOT NULL, upto_milli INTEGER NOT NULL, cents_km INTEGER NOT NULL, PRIMARY KEY (contract, upto_milli));
CREATE TABLE IF NOT EXISTS prices (week TEXT PRIMARY KEY, milli INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS rounds (
    id TEXT PRIMARY KEY, day TEXT NOT NULL, hall TEXT NOT NULL, plate TEXT NOT NULL, carrier TEXT NOT NULL,
    km INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS lines (
    id TEXT PRIMARY KEY, round TEXT NOT NULL UNIQUE, carrier TEXT NOT NULL, day TEXT NOT NULL, hall TEXT NOT NULL,
    km INTEGER NOT NULL, cents_km INTEGER NOT NULL, cents INTEGER NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
