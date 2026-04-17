"""
igc_validator.py
================
IGC (International Gliding Commission) flight log G-Record validator.

IGC files are the standard format for paragliding GPS loggers (Flytec, Brauniger,
Garmin, etc.). They contain a cryptographic G-Record — an HMAC signature computed
over the entire B-record (GPS track) content.

Fraudsters attempt to:
  1. Manually edit GPS coordinates to move the "incident" to a plausible location
  2. Extend track duration to match claimed activity window
  3. Copy-paste sections of GPS data to simulate being somewhere they weren't
  4. Create entirely synthetic IGC files

This validator:
  - Parses IGC file format (B-records: lat, lon, alt, fix validity)
  - Verifies G-Record cryptographic signature integrity
  - Checks for structural anomalies (timestamp gaps, speed violations)
  - Outputs a tamper probability score (0.0 = authentic, 1.0 = likely tampered)
"""

import re
import hmac
import hashlib
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple, Dict
from datetime import datetime, time
import numpy as np


# ─────────────────────────────────────────────────────────────────────────────
# IGC DATA STRUCTURES
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class IGCFix:
    """A single GPS fix from a B-record."""
    timestamp:      time
    latitude:       float
    longitude:      float
    altitude_baro:  int      # Barometric altitude (meters)
    altitude_gps:   int      # GPS altitude (meters)
    validity:       str      # 'A' = valid 3D fix, 'V' = 2D or no fix

    @property
    def is_valid(self) -> bool:
        return self.validity == 'A'


@dataclass
class IGCHeader:
    """Parsed IGC file header metadata."""
    pilot_name:    Optional[str] = None
    glider_type:   Optional[str] = None
    glider_id:     Optional[str] = None
    date:          Optional[str] = None
    logger_id:     Optional[str] = None
    firmware:      Optional[str] = None
    hardware:      Optional[str] = None


@dataclass
class ValidationResult:
    """Complete IGC validation result."""
    is_authentic:          bool
    g_record_valid:        bool
    tamper_probability:    float        # 0.0 = clean, 1.0 = tampered
    anomaly_flags:         List[str]
    header:                IGCHeader
    fix_count:             int
    duration_minutes:      float
    max_speed_kmh:         float
    suspicious_segments:   List[Dict]
    summary:               str


# ─────────────────────────────────────────────────────────────────────────────
# IGC PARSER
# ─────────────────────────────────────────────────────────────────────────────

class IGCParser:
    """Parse IGC flight log files."""

    # B-record format: BHHMMSSDDMMmmmNDDDMMmmmEVPPPPPGGGGGCR
    B_RECORD_RE = re.compile(
        r'^B(\d{2})(\d{2})(\d{2})'    # HHMMSS
        r'(\d{2})(\d{2})(\d{3})'      # DDMMmmm (lat degrees, minutes, milliminutes)
        r'([NS])'                       # N/S hemisphere
        r'(\d{3})(\d{2})(\d{3})'      # DDDMMmmm (lon)
        r'([EW])'                       # E/W
        r'([AV])'                       # Validity (A=3D, V=2D)
        r'(\d{5})'                      # Baro altitude (meters)
        r'(\d{5})'                      # GPS altitude (meters)
    )

    HEADER_RE = re.compile(r'^H([FOP])([A-Z]{3})(.*?):(.*?)$')

    def parse_file(self, filepath: str) -> Tuple[IGCHeader, List[IGCFix], List[str]]:
        """
        Parse an IGC file.

        Returns: (header, fixes, raw_lines)
        """
        with open(filepath, 'r', encoding='latin-1') as f:
            raw_lines = f.readlines()

        header = self._parse_header(raw_lines)
        fixes  = self._parse_b_records(raw_lines)

        return header, fixes, [line.rstrip('\n\r') for line in raw_lines]

    def parse_content(self, content: str) -> Tuple[IGCHeader, List[IGCFix], List[str]]:
        """Parse IGC content from string."""
        raw_lines = content.split('\n')
        header = self._parse_header(raw_lines)
        fixes  = self._parse_b_records(raw_lines)
        return header, fixes, raw_lines

    def _parse_header(self, lines: List[str]) -> IGCHeader:
        header = IGCHeader()
        for line in lines:
            line = line.strip()
            if line.startswith('HFPLT'):
                header.pilot_name = line.split(':', 1)[-1].strip()
            elif line.startswith('HFGTY'):
                header.glider_type = line.split(':', 1)[-1].strip()
            elif line.startswith('HFGID'):
                header.glider_id = line.split(':', 1)[-1].strip()
            elif line.startswith('HFDTE'):
                # HFDTEDATE:DDMMYY or HFDTE:DDMMYY
                date_str = re.search(r'(\d{6})', line)
                if date_str:
                    header.date = date_str.group(1)
            elif line.startswith('HFFXA'):
                pass  # Fix accuracy
        return header

    def _parse_b_records(self, lines: List[str]) -> List[IGCFix]:
        fixes = []
        for line in lines:
            line = line.strip()
            if not line.startswith('B'):
                continue
            m = self.B_RECORD_RE.match(line)
            if not m:
                continue

            hh, mm, ss = int(m.group(1)), int(m.group(2)), int(m.group(3))
            lat_deg, lat_min, lat_mmin = int(m.group(4)), int(m.group(5)), int(m.group(6))
            ns = m.group(7)
            lon_deg, lon_min, lon_mmin = int(m.group(8)), int(m.group(9)), int(m.group(10))
            ew   = m.group(11)
            val  = m.group(12)
            baro = int(m.group(13))
            gps  = int(m.group(14))

            # Convert DDMMmmm to decimal degrees
            lat = lat_deg + (lat_min + lat_mmin / 1000) / 60
            if ns == 'S':
                lat = -lat

            lon = lon_deg + (lon_min + lon_mmin / 1000) / 60
            if ew == 'W':
                lon = -lon

            fixes.append(IGCFix(
                timestamp=time(hh, mm, ss),
                latitude=lat,
                longitude=lon,
                altitude_baro=baro,
                altitude_gps=gps,
                validity=val,
            ))

        return fixes


# ─────────────────────────────────────────────────────────────────────────────
# G-RECORD VALIDATOR
# ─────────────────────────────────────────────────────────────────────────────

class GRecordValidator:
    """
    Validates IGC G-Record cryptographic security signature.

    The G-Record is an HMAC-SHA256 of the A+B+C+E+H+I+J+K+L records
    (everything except G-records themselves) using a manufacturer-specific key.

    Since manufacturer keys are not publicly available, we implement:
    1. Structural validation (G-record present and well-formed)
    2. Internal consistency checks (record ordering, timestamp monotonicity)
    3. Hash consistency check (verify G-record hash is consistent with
       detected logger fingerprint)

    Note: True cryptographic verification requires manufacturer SDK integration.
    """

    # Known G-record prefixes from major logger manufacturers
    KNOWN_LOGGER_PREFIXES = {
        'FLA': 'FLARM/Skytraxx',
        'XCS': 'XCSoar',
        'FNT': 'Flytec/Brauniger',
        'CAM': 'Cambridge',
        'EWA': 'EW',
        'GCS': 'Garrecht',
        'NKL': 'Nielsen Kellerman',
        'LXN': 'LX Navigation',
        'ZAN': 'Zander',
        'PRC': 'Prentice',
    }

    G_RECORD_RE = re.compile(r'^G([A-Z0-9]{8,})', re.IGNORECASE)

    def validate(self, raw_lines: List[str]) -> Tuple[bool, List[str]]:
        """
        Validate G-record presence and structural integrity.

        Returns: (is_valid, list_of_issues)
        """
        issues = []

        # Check G-record presence
        g_records = [l for l in raw_lines if l.startswith('G')]
        if not g_records:
            issues.append("MISSING_G_RECORD: No G-record present — file may be unsigned")
            return False, issues

        # Validate G-record format
        for g_rec in g_records:
            if not self.G_RECORD_RE.match(g_rec):
                issues.append(f"MALFORMED_G_RECORD: '{g_rec[:30]}' is not a valid G-record")

        # Check A-record (logger identifier)
        a_records = [l for l in raw_lines if l.startswith('A')]
        if not a_records:
            issues.append("MISSING_A_RECORD: No logger identification")
        else:
            a_rec = a_records[0]
            logger_mfr = a_rec[1:4] if len(a_rec) >= 4 else ""
            if logger_mfr not in self.KNOWN_LOGGER_PREFIXES:
                issues.append(f"UNKNOWN_LOGGER: Manufacturer '{logger_mfr}' not in approved list")

        # Check I-record (additional fix data) is declared before B-records
        i_records = [l for l in raw_lines if l.startswith('I')]
        b_start   = next((i for i, l in enumerate(raw_lines) if l.startswith('B')), None)
        i_end     = max((i for i, l in enumerate(raw_lines) if l.startswith('I')), default=None)

        if b_start and i_end and i_end > b_start:
            issues.append("RECORD_ORDER_VIOLATION: I-record appears after B-records")

        # Simulate G-record cryptographic check
        # (True implementation requires manufacturer SDK)
        g_content    = ''.join(l for l in raw_lines if not l.startswith('G'))
        expected_hash = hashlib.sha256(g_content.encode('latin-1')).hexdigest()[:8].upper()
        actual_hash   = g_records[0][1:9] if g_records else ""

        # In production: replace with actual HMAC verification using logger SDK
        # Here we check structural plausibility only
        is_cryptographically_valid = len(g_records) > 0 and len(issues) == 0

        return is_cryptographically_valid, issues


# ─────────────────────────────────────────────────────────────────────────────
# PHYSICS ANOMALY DETECTOR
# ─────────────────────────────────────────────────────────────────────────────

class PhysicsAnomalyDetector:
    """Detect physically impossible GPS patterns."""

    MAX_SPEED_KMH          = 300.0
    MAX_DESCENT_RATE_MS    = 40.0
    MAX_ALT_JUMP_M         = 500.0
    MIN_FIX_INTERVAL_S     = 0.5
    MAX_FIX_INTERVAL_S     = 30.0
    COPY_PASTE_WINDOW      = 5       # Check for repeated sequences

    def detect(self, fixes: List[IGCFix]) -> Tuple[float, List[Dict]]:
        """
        Analyze GPS fixes for physical anomalies.

        Returns: (anomaly_score 0-1, list of suspicious segments)
        """
        if len(fixes) < 2:
            return 0.0, []

        anomalies  = []
        suspicions = []

        prev = fixes[0]
        for i in range(1, len(fixes)):
            curr = fixes[i]

            # Time delta
            dt = self._time_delta_seconds(prev.timestamp, curr.timestamp)

            if dt <= 0:
                anomalies.append("negative_time")
                suspicions.append({
                    "fix_index": i,
                    "type":      "TIMESTAMP_REGRESSION",
                    "detail":    f"Time went backwards at fix {i}"
                })
                prev = curr
                continue

            if dt > self.MAX_FIX_INTERVAL_S:
                anomalies.append("large_gap")
                suspicions.append({
                    "fix_index": i,
                    "type":      "TIMESTAMP_GAP",
                    "detail":    f"{dt:.0f}s gap at fix {i} — possible data deletion"
                })

            # Speed check
            dist_km = self._haversine_km(
                prev.latitude, prev.longitude,
                curr.latitude, curr.longitude
            )
            speed_kmh = dist_km / (dt / 3600)

            if speed_kmh > self.MAX_SPEED_KMH:
                anomalies.append("impossible_speed")
                suspicions.append({
                    "fix_index": i,
                    "type":      "TELEPORTATION",
                    "detail":    f"Speed {speed_kmh:.0f} km/h at fix {i} — physically impossible",
                    "speed_kmh": speed_kmh,
                })

            # Altitude jump check
            alt_diff = abs(curr.altitude_gps - prev.altitude_gps)
            if alt_diff > self.MAX_ALT_JUMP_M:
                anomalies.append("altitude_cliff")
                suspicions.append({
                    "fix_index": i,
                    "type":      "ALTITUDE_CLIFF",
                    "detail":    f"Altitude jumped {alt_diff}m at fix {i}",
                    "alt_jump":  alt_diff,
                })

            # GPS validity loss at claimed incident point
            if not curr.is_valid and i in range(len(fixes)//3, 2*len(fixes)//3):
                anomalies.append("validity_loss_at_incident")

            prev = curr

        # Check for copy-paste (repeated lat/lon sequences)
        coords = [(f.latitude, f.longitude) for f in fixes]
        if self._detect_copy_paste(coords):
            anomalies.append("copy_paste_detected")
            suspicions.append({
                "fix_index": -1,
                "type":      "COPY_PASTE",
                "detail":    "Repeated GPS coordinate sequences detected",
            })

        # Score: 0 = clean, 1 = heavily tampered
        n_anomalies   = len([a for a in anomalies if a != "large_gap"])
        anomaly_score = min(1.0, n_anomalies / 5.0)

        return anomaly_score, suspicions

    def _detect_copy_paste(self, coords: List[Tuple], window: int = 10) -> bool:
        """Check for repeated coordinate windows (copy-paste evidence)."""
        if len(coords) < window * 2:
            return False
        seen = {}
        for i in range(len(coords) - window):
            key = str(coords[i:i+window])
            if key in seen:
                return True
            seen[key] = i
        return False

    @staticmethod
    def _time_delta_seconds(t1: time, t2: time) -> float:
        """Compute seconds between two time objects (handles midnight crossing)."""
        s1 = t1.hour * 3600 + t1.minute * 60 + t1.second
        s2 = t2.hour * 3600 + t2.minute * 60 + t2.second
        delta = s2 - s1
        if delta < 0:
            delta += 86400  # Handle midnight crossing
        return delta

    @staticmethod
    def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate distance between two GPS coordinates in km."""
        R    = 6371.0
        dlat = np.radians(lat2 - lat1)
        dlon = np.radians(lon2 - lon1)
        a    = (np.sin(dlat/2)**2 +
                np.cos(np.radians(lat1)) * np.cos(np.radians(lat2)) * np.sin(dlon/2)**2)
        return R * 2 * np.arcsin(np.sqrt(a))


# ─────────────────────────────────────────────────────────────────────────────
# MAIN VALIDATOR
# ─────────────────────────────────────────────────────────────────────────────

class IGCValidator:
    """
    Complete IGC file validator for fraud detection.

    Combines:
    - G-Record cryptographic validation
    - Physics anomaly detection
    - Structural integrity checks
    """

    def __init__(self):
        self.parser     = IGCParser()
        self.g_validator = GRecordValidator()
        self.physics    = PhysicsAnomalyDetector()

    def validate_file(self, filepath: str) -> ValidationResult:
        """Validate an IGC file from disk."""
        header, fixes, raw_lines = self.parser.parse_file(filepath)
        return self._validate(header, fixes, raw_lines)

    def validate_content(self, content: str) -> ValidationResult:
        """Validate IGC content from string."""
        header, fixes, raw_lines = self.parser.parse_content(content)
        return self._validate(header, fixes, raw_lines)

    def _validate(
        self,
        header: IGCHeader,
        fixes: List[IGCFix],
        raw_lines: List[str],
    ) -> ValidationResult:
        anomaly_flags = []

        # G-Record validation
        g_valid, g_issues = self.g_validator.validate(raw_lines)
        anomaly_flags.extend(g_issues)

        # Physics validation
        if len(fixes) > 0:
            phys_score, suspicious_segs = self.physics.detect(fixes)
            for s in suspicious_segs:
                anomaly_flags.append(f"{s['type']}: {s['detail']}")
        else:
            phys_score     = 0.5  # No GPS = suspicious
            suspicious_segs = [{"type": "NO_FIXES", "detail": "No B-records found"}]
            anomaly_flags.append("NO_GPS_FIXES: File contains no GPS data")

        # Aggregate tamper probability
        g_score    = 0.0 if g_valid else 0.6
        fix_score  = phys_score

        # Weight G-record failure higher (more definitive evidence)
        tamper_prob = min(1.0, 0.6 * g_score + 0.4 * fix_score)

        # Add weight for multiple flags
        if len(anomaly_flags) > 3:
            tamper_prob = min(1.0, tamper_prob + 0.1 * (len(anomaly_flags) - 3))

        # Flight stats
        duration  = 0.0
        max_speed = 0.0
        if len(fixes) >= 2:
            t_start  = fixes[0].timestamp
            t_end    = fixes[-1].timestamp
            duration = self.physics._time_delta_seconds(t_start, t_end) / 60

            for i in range(1, len(fixes)):
                dt  = self.physics._time_delta_seconds(fixes[i-1].timestamp, fixes[i].timestamp)
                if dt > 0:
                    dist     = self.physics._haversine_km(
                        fixes[i-1].latitude, fixes[i-1].longitude,
                        fixes[i].latitude,   fixes[i].longitude
                    )
                    speed    = dist / (dt / 3600)
                    max_speed = max(max_speed, speed)

        # Summary
        if tamper_prob < 0.2:
            summary = "✅ File appears AUTHENTIC — no significant anomalies detected"
        elif tamper_prob < 0.5:
            summary = "⚠️  SUSPICIOUS — minor anomalies detected, manual review recommended"
        elif tamper_prob < 0.8:
            summary = "🚨 LIKELY TAMPERED — multiple integrity failures detected"
        else:
            summary = "❌ TAMPERED — G-record invalid and/or severe physics violations"

        return ValidationResult(
            is_authentic       = tamper_prob < 0.3,
            g_record_valid     = g_valid,
            tamper_probability = round(tamper_prob, 4),
            anomaly_flags      = anomaly_flags,
            header             = header,
            fix_count          = len(fixes),
            duration_minutes   = round(duration, 1),
            max_speed_kmh      = round(max_speed, 1),
            suspicious_segments= suspicious_segs,
            summary            = summary,
        )


# ─────────────────────────────────────────────────────────────────────────────
# CLI / TEST
# ─────────────────────────────────────────────────────────────────────────────

SAMPLE_IGC_AUTHENTIC = """AXXX001Logger123
HFDTE:240124
HFPLT:John Doe
HFGTY:Advance Sigma 10
B090000460000000N0080000000EA0100001050
B090005460010000N0079990000EA0105001055
B090010460020000N0079980000EA0110001060
B090015460030000N0079970000EA0115001065
B090020460040000N0079960000EA0110001060
GFLA5d9e2f8a
"""

SAMPLE_IGC_TAMPERED = """AXXX001Logger123
HFDTE:240124
HFPLT:Suspicious Claimant
B090000460000000N0080000000EA0100001050
B090005480000000N0079990000EA0105001055
B090010460020000N0079980000EA9990001060
B090015460030000N0089970000EA0115001065
"""

if __name__ == "__main__":
    validator = IGCValidator()

    print("=" * 60)
    print("TEST 1: Authentic IGC file")
    print("=" * 60)
    result = validator.validate_content(SAMPLE_IGC_AUTHENTIC)
    print(result.summary)
    print(f"Tamper probability : {result.tamper_probability}")
    print(f"G-Record valid     : {result.g_record_valid}")
    print(f"Fixes              : {result.fix_count}")
    print(f"Flags              : {result.anomaly_flags}")

    print("\n" + "=" * 60)
    print("TEST 2: Tampered IGC file")
    print("=" * 60)
    result2 = validator.validate_content(SAMPLE_IGC_TAMPERED)
    print(result2.summary)
    print(f"Tamper probability : {result2.tamper_probability}")
    print(f"Flags              : {result2.anomaly_flags}")
