from __future__ import annotations

from datetime import date
from typing import Any

from geoalchemy2.elements import WKTElement
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import (
    Block,
    DataSource,
    District,
    DistrictFactSheet,
    FraRuleDefinition,
    FraStatistics,
    GisFeature,
    GovernmentScheme,
    MprStateReport,
    Notification,
    State,
    User,
)

# ---------------------------------------------------------------------------
# 1. OFFICIAL MPR JULY 2025 DATA (Ministry of Tribal Affairs, Govt. of India)
#    Source: MPR July 2025.pdf, status as on 31.07.2025 (and 30.06.2025 in Annex-II-A)
# ---------------------------------------------------------------------------

STATE_META: dict[str, dict[str, Any]] = {
    "Andhra Pradesh": {"code": "AP", "lat": 15.9129, "lon": 79.7400, "lwe": True},
    "Assam": {"code": "AS", "lat": 26.2006, "lon": 92.9376, "lwe": False},
    "Bihar": {"code": "BR", "lat": 25.0961, "lon": 85.3131, "lwe": True},
    "Chhattisgarh": {"code": "CG", "lat": 21.2787, "lon": 81.8661, "lwe": True},
    "Goa": {"code": "GA", "lat": 15.2993, "lon": 74.1240, "lwe": False},
    "Gujarat": {"code": "GJ", "lat": 22.2587, "lon": 71.1924, "lwe": False},
    "Himachal Pradesh": {"code": "HP", "lat": 31.1048, "lon": 77.1734, "lwe": False},
    "Jharkhand": {"code": "JH", "lat": 23.6102, "lon": 85.2799, "lwe": True},
    "Karnataka": {"code": "KA", "lat": 15.3173, "lon": 75.7139, "lwe": False},
    "Kerala": {"code": "KL", "lat": 10.8505, "lon": 76.2711, "lwe": True},
    "Madhya Pradesh": {"code": "MP", "lat": 22.9734, "lon": 78.6569, "lwe": True},
    "Maharashtra": {"code": "MH", "lat": 19.7515, "lon": 75.7139, "lwe": True},
    "Odisha": {"code": "OD", "lat": 20.9517, "lon": 85.0985, "lwe": True},
    "Rajasthan": {"code": "RJ", "lat": 27.0238, "lon": 74.2179, "lwe": False},
    "Tamil Nadu": {"code": "TN", "lat": 11.1271, "lon": 78.6569, "lwe": False},
    "Telangana": {"code": "TS", "lat": 18.1124, "lon": 79.0193, "lwe": True},
    "Tripura": {"code": "TR", "lat": 23.9408, "lon": 91.9882, "lwe": False},
    "Uttar Pradesh": {"code": "UP", "lat": 26.8467, "lon": 80.9462, "lwe": True},
    "Uttarakhand": {"code": "UK", "lat": 30.0668, "lon": 79.0193, "lwe": False},
    "West Bengal": {"code": "WB", "lat": 22.9868, "lon": 87.8550, "lwe": True},
    "Jammu & Kashmir": {"code": "JK", "lat": 33.7782, "lon": 76.5762, "lwe": False},
    # Remark-only States/UTs (MPR pp. 5-6)
    "Arunachal Pradesh": {"code": "AR", "lat": 28.2180, "lon": 94.7278, "lwe": False},
    "Haryana": {"code": "HR", "lat": 29.0588, "lon": 76.0856, "lwe": False},
    "Manipur": {"code": "MN", "lat": 24.6637, "lon": 93.9063, "lwe": False},
    "Meghalaya": {"code": "ML", "lat": 25.4670, "lon": 91.3662, "lwe": False},
    "Mizoram": {"code": "MZ", "lat": 23.1645, "lon": 92.9376, "lwe": False},
    "Nagaland": {"code": "NL", "lat": 26.1584, "lon": 94.5624, "lwe": False},
    "Sikkim": {"code": "SK", "lat": 27.5330, "lon": 88.5122, "lwe": False},
    "A&N Islands": {"code": "AN", "lat": 11.7401, "lon": 92.6586, "lwe": False},
    "D&N Haveli Daman & Diu": {"code": "DN", "lat": 20.1809, "lon": 73.0169, "lwe": False},
    "Lakshadweep": {"code": "LD", "lat": 10.5667, "lon": 72.6417, "lwe": False},
    "Puducherry": {"code": "PY", "lat": 11.9416, "lon": 79.8083, "lwe": False},
    "Ladakh": {"code": "LA", "lat": 34.1526, "lon": 77.5771, "lwe": False},
}

# Verified row-by-row against MPR July 2025.pdf pages 3, 4, 7, 8, 9
MPR_JULY_2025_STATES: list[dict[str, Any]] = [
    {
        "sno": 1, "state": "Andhra Pradesh",
        "readiness": ("Y", "Y", "Y", "Y", "Y", "Y", "Y"),
        "rec_ind": 285098, "rec_com": 3294, "rec_tot": 288392,
        "rec_june": (285098, 3294, 288392), "rec_cur": 0,
        "gs": (267889, 0, 267889), "sdlc": (244946, 2014, 246960), "dlc": (226651, 1822, 228473),
        "tit_ind": 226651, "tit_com": 1822, "tit_tot": 228473,
        "tit_june": (226651, 1822, 228473), "tit_cur": 0,
        "acres": (454706.0, 526454.0, 981160.0), "ha": (184013.0, 213049.0, 397062.0),
        "rej": (56940, 1470, 58410), "disp": 286883, "pct_disp": 99.48, "pct_tit": 79.22,
    },
    {
        "sno": 2, "state": "Assam",
        "readiness": ("Y", "Y", "Y", "Y", "Y", "Y", "Y"),
        "rec_ind": 148965, "rec_com": 6046, "rec_tot": 155011,
        "rec_june": (148965, 6046, 155011), "rec_cur": 0,
        "gs": (None, None, None), "sdlc": (None, None, None), "dlc": (None, None, None),
        "tit_ind": 57325, "tit_com": 1477, "tit_tot": 58802,
        "tit_june": (57325, 1477, 58802), "tit_cur": 0,
        "acres": (None, None, None), "ha": (None, None, None),
        "rej": (None, None, None), "disp": 58802, "pct_disp": 37.93, "pct_tit": 37.93,
        "remarks": "NA/NR reported for GS/SDLC/DLC stages, forest land extent, and rejections.",
    },
    {
        "sno": 3, "state": "Bihar",
        "readiness": ("Y", "Y", "Y", "Y", "-", "Y", "Y"),
        "rec_ind": 4696, "rec_com": 0, "rec_tot": 4696,
        "rec_june": (4696, 0, 4696), "rec_cur": 0,
        "gs": (4696, 0, 4696), "sdlc": (4696, 0, 4696), "dlc": (200, 0, 200),
        "tit_ind": 191, "tit_com": 0, "tit_tot": 191,
        "tit_june": (191, 0, 191), "tit_cur": 0,
        "acres": (53.03, 0.0, 53.0), "ha": (21.0, 0.0, 21.0),
        "rej": (4496, 0, 4496), "disp": 4687, "pct_disp": 99.81, "pct_tit": 4.07,
        "remarks": "State indicated translation of Act & Rules pending ('-') in Annexure-I.",
    },
    {
        "sno": 4, "state": "Chhattisgarh",
        "readiness": ("Y", "Y", "Y", "Y", "Y", "Y", "Y"),
        "rec_ind": 890220, "rec_com": 57259, "rec_tot": 947479,
        "rec_june": (890220, 57259, 947479), "rec_cur": 0,
        "gs": (786007, 57079, 843086), "sdlc": (785920, 55919, 841839), "dlc": (481836, 52685, 534521),
        "tit_ind": 481432, "tit_com": 52636, "tit_tot": 534068,
        "tit_june": (481432, 52636, 534068), "tit_cur": 0,
        "acres": (949770.89, 9102957.49, 10052728.38), "ha": (384359.0, 3683839.0, 4068198.0),
        "rej": (403129, 3658, 406787), "disp": 940855, "pct_disp": 99.30, "pct_tit": 56.37,
    },
    {
        "sno": 5, "state": "Goa",
        "readiness": ("Y", "Y", "Y", "Y", "Y", "Y", "Y"),
        "rec_ind": 9757, "rec_com": 379, "rec_tot": 10136,
        "rec_june": (9757, 379, 10136), "rec_cur": 0,
        "gs": (4802, 81, 4883), "sdlc": (3467, 54, 3521), "dlc": (2288, 21, 2309),
        "tit_ind": 856, "tit_com": 15, "tit_tot": 871,
        "tit_june": (856, 15, 871), "tit_cur": 0,
        "acres": (1506.45, 18.66, 1525.11), "ha": (610.0, 8.0, 617.0),
        "rej": (930, 21, 951), "disp": 1822, "pct_disp": 17.98, "pct_tit": 8.59,
    },
    {
        "sno": 6, "state": "Gujarat",
        "readiness": ("Y", "Y", "Y", "Y", "Y", "Y", "Y"),
        "rec_ind": 183055, "rec_com": 7187, "rec_tot": 190242,
        "rec_june": (183055, 7187, 190242), "rec_cur": 0,
        "gs": (179718, 6474, 186192), "sdlc": (113721, 5689, 119410), "dlc": (98732, 4792, 103524),
        "tit_ind": 98732, "tit_com": 4792, "tit_tot": 103524,
        "tit_june": (98732, 4792, 103524), "tit_cur": 0,
        "acres": (168448.83, 1240680.15, 1409128.99), "ha": (68169.0, 502086.0, 570255.0),
        "rej": (0, 2331, 2331), "disp": 105855, "pct_disp": 55.64, "pct_tit": 54.42,
    },
    {
        "sno": 7, "state": "Himachal Pradesh",
        "readiness": ("Y", "Y", "Y", "Y", "Y", "Y", "Y"),
        "rec_ind": 4981, "rec_com": 683, "rec_tot": 5664,
        "rec_june": (4883, 683, 5566), "rec_cur": 98,
        "gs": (2684, 392, 3076), "sdlc": (1350, 208, 1558), "dlc": (755, 146, 901),
        "tit_ind": 755, "tit_com": 146, "tit_tot": 901,
        "tit_june": (662, 146, 808), "tit_cur": 93,
        "acres": (138.84, 62677.24, 62816.08), "ha": (56.0, 25365.0, 25421.0),
        "rej": (52, 2, 54), "disp": 955, "pct_disp": 16.86, "pct_tit": 15.91,
    },
    {
        "sno": 8, "state": "Jharkhand",
        "readiness": ("Y", "Y", "Y", "Y", "Y", "Y", "Y"),
        "rec_ind": 107032, "rec_com": 3724, "rec_tot": 110756,
        "rec_june": (107032, 3724, 110756), "rec_cur": 0,
        "gs": (69105, 2531, 71636), "sdlc": (63596, 2135, 65731), "dlc": (59930, 2121, 62051),
        "tit_ind": 59866, "tit_com": 2104, "tit_tot": 61970,
        "tit_june": (59866, 2104, 61970), "tit_cur": 0,
        "acres": (153395.86, 103758.97, 257154.83), "ha": (62077.0, 41990.0, 104067.0),
        "rej": (26370, 1737, 28107), "disp": 90077, "pct_disp": 81.33, "pct_tit": 55.95,
    },
    {
        "sno": 9, "state": "Karnataka",
        "readiness": ("Y", "Y", "Y", "Y", "Y", "Y", "Y"),
        "rec_ind": 289236, "rec_com": 5940, "rec_tot": 295176,
        "rec_june": (288549, 5940, 294489), "rec_cur": 687,
        "gs": (150301, 3772, 154073), "sdlc": (16833, 1470, 18303), "dlc": (15355, 1345, 16700),
        "tit_ind": 15355, "tit_com": 1345, "tit_tot": 16700,
        "tit_june": (14981, 1345, 16326), "tit_cur": 374,
        "acres": (20296.12, 43478.0, 63774.12), "ha": (8214.0, 17595.0, 25808.0),
        "rej": (258109, 4270, 262379), "disp": 279079, "pct_disp": 94.55, "pct_tit": 5.66,
    },
    {
        "sno": 10, "state": "Kerala",
        "readiness": ("Y", "Y", "Y", "Y", "Y", "Y", "Y"),
        "rec_ind": 44455, "rec_com": 1014, "rec_tot": 45469,
        "rec_june": (44455, 1014, 45469), "rec_cur": 0,
        "gs": (39773, 730, 40503), "sdlc": (30492, 555, 31047), "dlc": (29661, 438, 30099),
        "tit_ind": 29422, "tit_com": 282, "tit_tot": 29704,
        "tit_june": (29422, 282, 29704), "tit_cur": 0,
        "acres": (38810.58, 788651.25, 827461.83), "ha": (15706.0, 319156.0, 334862.0),
        "rej": (12539, 296, 12835), "disp": 42539, "pct_disp": 93.56, "pct_tit": 65.33,
    },
    {
        "sno": 11, "state": "Madhya Pradesh",
        "readiness": ("Y", "Y", "Y", "Y", "Y", "Y", "Y"),
        "rec_ind": 585326, "rec_com": 42187, "rec_tot": 627513,
        "rec_june": (585326, 42187, 627513), "rec_cur": 0,
        "gs": (585326, 42187, 627513), "sdlc": (585326, 42187, 627513), "dlc": (275110, 29996, 305106),
        "tit_ind": 266901, "tit_com": 27976, "tit_tot": 294877,
        "tit_june": (266901, 27976, 294877), "tit_cur": 0,
        "acres": (903533.06, 1463614.46, 2367147.52), "ha": (365647.0, 592304.0, 957951.0),
        "rej": (310216, 12191, 322407), "disp": 617284, "pct_disp": 98.37, "pct_tit": 46.99,
    },
    {
        "sno": 12, "state": "Maharashtra",
        "readiness": ("Y", "Y", "Y", "Y", "Y", "Y", "Y"),
        "rec_ind": 397897, "rec_com": 11259, "rec_tot": 409156,
        "rec_june": (397897, 11259, 409156), "rec_cur": 0,
        "gs": (363117, 11048, 374165), "sdlc": (164767, 9299, 174066), "dlc": (199985, 8696, 208681),
        "tit_ind": 199667, "tit_com": 8668, "tit_tot": 208335,
        "tit_june": (199667, 8668, 208335), "tit_cur": 0,
        "acres": (461491.25, 3371497.43, 3832988.68), "ha": (186759.0, 1364398.0, 1551157.0),
        "rej": (170487, 2144, 172631), "disp": 380966, "pct_disp": 93.11, "pct_tit": 50.92,
    },
    {
        "sno": 13, "state": "Odisha",
        "readiness": ("Y", "Y", "Y", "Y", "Y", "Y", "Y"),
        "rec_ind": 732530, "rec_com": 35843, "rec_tot": 768373,
        "rec_june": (730908, 35457, 766365), "rec_cur": 2008,
        "gs": (567439, 12630, 580069), "sdlc": (485721, 12113, 497834), "dlc": (470432, 12103, 482535),
        "tit_ind": 463129, "tit_com": 8990, "tit_tot": 472119,
        "tit_june": (462996, 8872, 471868), "tit_cur": 251,
        "acres": (676078.86, 763729.0, 1439807.86), "ha": (273600.0, 309070.0, 582670.0),
        "rej": (145762, 578, 146340), "disp": 618459, "pct_disp": 80.49, "pct_tit": 61.44,
    },
    {
        "sno": 14, "state": "Rajasthan",
        "readiness": ("Y", "Y", "Y", "Y", "Y", "Y", "Y"),
        "rec_ind": 113162, "rec_com": 5213, "rec_tot": 118375,
        "rec_june": (113162, 5213, 118375), "rec_cur": 0,
        "gs": (71724, 4609, 76333), "sdlc": (60598, 3251, 63849), "dlc": (49215, 2551, 51766),
        "tit_ind": 49215, "tit_com": 2551, "tit_tot": 51766,
        "tit_june": (49215, 2551, 51766), "tit_cur": 0,
        "acres": (70387.18, 239763.95, 310151.13), "ha": (28485.0, 97029.0, 125514.0),
        "rej": (63466, 2455, 65921), "disp": 117687, "pct_disp": 99.42, "pct_tit": 43.73,
    },
    {
        "sno": 15, "state": "Tamil Nadu",
        "readiness": ("Y", "Y", "Y", "Y", "Y", "Y", "-"),
        "rec_ind": 33119, "rec_com": 1548, "rec_tot": 34667,
        "rec_june": (33119, 1548, 34667), "rec_cur": 0,
        "gs": (26233, 1349, 27582), "sdlc": (15698, 1274, 16972), "dlc": (15471, 1097, 16568),
        "tit_ind": 15442, "tit_com": 1066, "tit_tot": 16508,
        "tit_june": (15442, 1066, 16508), "tit_cur": 0,
        "acres": (22104.80, 60468.77, 82573.57), "ha": (8946.0, 24471.0, 33416.0),
        "rej": (12293, 418, 12711), "disp": 29219, "pct_disp": 84.28, "pct_tit": 47.62,
    },
    {
        "sno": 16, "state": "Telangana",
        "readiness": ("Y", "Y", "Y", "Y", "Y", "Y", "Y"),
        "rec_ind": 651822, "rec_com": 3427, "rec_tot": 655249,
        "rec_june": (651822, 3427, 655249), "rec_cur": 0,
        "gs": (651822, 3427, 655249), "sdlc": (230735, 721, 231456), "dlc": (230735, 721, 231456),
        "tit_ind": 230735, "tit_com": 721, "tit_tot": 231456,
        "tit_june": (230735, 721, 231456), "tit_cur": 0,
        "acres": (669689.14, 457663.17, 1127352.32), "ha": (271014.0, 185210.0, 456224.0),
        "rej": (92744, 1682, 94426), "disp": 325882, "pct_disp": 49.73, "pct_tit": 35.32,
    },
    {
        "sno": 17, "state": "Tripura",
        "readiness": ("Y", "Y", "Y", "Y", "Y", "Y", "Y"),
        "rec_ind": 200557, "rec_com": 164, "rec_tot": 200721,
        "rec_june": (200557, 164, 200721), "rec_cur": 0,
        "gs": (153113, 144, 153257), "sdlc": (136299, 138, 136437), "dlc": (131692, 101, 131793),
        "tit_ind": 127931, "tit_com": 101, "tit_tot": 128032,
        "tit_june": (127931, 101, 128032), "tit_cur": 0,
        "acres": (465192.88, 552.40, 465745.28), "ha": (188257.0, 224.0, 188481.0),
        "rej": (68785, 63, 68848), "disp": 196880, "pct_disp": 98.09, "pct_tit": 63.79,
    },
    {
        "sno": 18, "state": "Uttar Pradesh",
        "readiness": ("Y", "Y", "Y", "Y", "Y", "Y", "Y"),
        "rec_ind": 92972, "rec_com": 1194, "rec_tot": 94166,
        "rec_june": (92972, 1194, 94166), "rec_cur": 0,
        "gs": (82598, 1048, 83646), "sdlc": (22703, 861, 23479), "dlc": (18049, 861, 18910),
        "tit_ind": 22537, "tit_com": 893, "tit_tot": 23430,
        "tit_june": (22537, 893, 23430), "tit_cur": 0,
        "acres": (None, None, None), "ha": (None, None, None),
        "rej": (70435, 301, 70736), "disp": 94166, "pct_disp": 100.00, "pct_tit": 24.88,
        "remarks": "Forest land area for titles distributed marked NA/NR in MPR.",
    },
    {
        "sno": 19, "state": "Uttarakhand",
        "readiness": ("Y", "Y", "Y", "Y", "Y", "Y", "Y"),
        "rec_ind": 3587, "rec_com": 3091, "rec_tot": 6678,
        "rec_june": (3587, 3091, 6678), "rec_cur": 0,
        "gs": (None, None, None), "sdlc": (None, None, None), "dlc": (None, None, None),
        "tit_ind": 184, "tit_com": 1, "tit_tot": 185,
        "tit_june": (184, 1, 185), "tit_cur": 0,
        "acres": (0.0, 0.0, 0.0), "ha": (None, None, None),
        "rej": (3403, 3090, 6493), "disp": 6678, "pct_disp": 100.00, "pct_tit": 2.77,
    },
    {
        "sno": 20, "state": "West Bengal",
        "readiness": ("Y", "Y", "Y", "Y", "Y", "Y", "Y"),
        "rec_ind": 131962, "rec_com": 10119, "rec_tot": 142081,
        "rec_june": (131962, 10119, 142081), "rec_cur": 0,
        "gs": (51588, 1022, 52610), "sdlc": (51052, 845, 51897), "dlc": (44444, 686, 45130),
        "tit_ind": 44444, "tit_com": 686, "tit_tot": 45130,
        "tit_june": (44444, 686, 45130), "tit_cur": 0,
        "acres": (21014.27, 572.03, 21586.29), "ha": (8504.0, 231.0, 8736.0),
        "rej": (87333, 9254, 96587), "disp": 141717, "pct_disp": 99.74, "pct_tit": 31.76,
    },
    {
        "sno": 21, "state": "Jammu & Kashmir",
        "readiness": ("Y", "Y", "Y", "Y", "Y", "Y", "Y"),
        "rec_ind": 33233, "rec_com": 12857, "rec_tot": 46090,
        "rec_june": (33233, 12857, 46090), "rec_cur": 0,
        "gs": (None, None, None), "sdlc": (None, None, None), "dlc": (315, 4190, 4505),
        "tit_ind": 429, "tit_com": 5591, "tit_tot": 6020,
        "tit_june": (429, 5591, 6020), "tit_cur": 0,
        "acres": (None, None, None), "ha": (None, None, None),
        "rej": (32727, 7197, 39924), "disp": 45944, "pct_disp": 99.68, "pct_tit": 13.06,
    },
]

MPR_REMARK_STATES: list[dict[str, Any]] = [
    {"sno": 1, "state": "Arunachal Pradesh", "remarks": "100% tribal dominated State; almost all lands wholly possessed by ethnic tribal groups; no claims received under FRA 2006."},
    {"sno": 2, "state": "Haryana", "remarks": "No Scheduled Tribes and other traditional forest dwellers living in the forests of Haryana."},
    {"sno": 3, "state": "Manipur", "remarks": "No substantial progress apart from reserved forest/wildlife sanctuaries; tribal communities already hold ancestral forest land ownership."},
    {"sno": 4, "state": "Meghalaya", "remarks": "76.44% forest cover (only 5.10% direct State Forest Dept control); major forest areas administered by Syiem, Dolloi, Nokma; identifying institution under 6th Schedule to substitute Gram Sabha."},
    {"sno": 5, "state": "Mizoram", "remarks": "Sixth Schedule State (~100% ST sharing common ownership); Governor passed order dated 21.08.2024 to adopt FRA implementation in Mizoram."},
    {"sno": 6, "state": "Nagaland", "remarks": "Under Article 371A of the Constitution, FRA 2006 is not applicable unless Legislative Assembly decides by resolution (none passed yet)."},
    {"sno": 7, "state": "Sikkim", "remarks": "In Sikkim, no FDSTs/OTFDs in strict terms; most STs hold revenue land in own name."},
    {"sno": 8, "state": "A&N Islands", "remarks": "Area inhabited by STs declared Reserved Areas under A&N Islands (Protection of Aboriginal Tribes) Regulation; NIL information reported."},
    {"sno": 9, "state": "D&N Haveli Daman & Diu", "remarks": "No village declared as forest village in Daman & Diu per Forest Department records."},
    {"sno": 10, "state": "Lakshadweep", "remarks": "No terrestrial forests and no forest tribes or traditional forest dwellers."},
    {"sno": 11, "state": "Puducherry", "remarks": "No recorded Reserved or Protected Forest land; notified STs do not reside on Forest Land."},
    {"sno": 12, "state": "Ladakh", "remarks": "UT of Ladakh has started the FRA process and furnished NIL data for MPR."},
]

ODISHA_FACT_SHEETS: list[dict[str, Any]] = [
    {
        "district_name": "Angul",
        "code": "OD-ANG",
        "lat": 20.8444,
        "lon": 85.1511,
        "is_lwe": False,
        "blocks_count": 8,
        "gps_count": 209,
        "total_villages": 1910,
        "inhabited_villages": 1661,
        "uninhabited_villages": 249,
        "fra_potential_villages": 1395,
        "fra_non_potential_villages": 266,
        "unsurveyed_villages": 9,
        "forest_fringe_villages": 672,
        "villages_with_forest_land": 1276,
        "total_forest_area_sqkm": 2754.88,
        "potential_fra_area_sqkm": 1219.20,
        "potential_ifr_sqkm": 352.28,
        "potential_cfr_sqkm": 866.92,
        "page_number": 8,
        "bbox": (84.35, 20.62, 85.42, 21.45),
        "blocks": [
            ("Kishorenagar", 20.93, 84.55),
            ("Athamallik", 20.72, 84.53),
            ("Chhendipada", 21.08, 84.88),
            ("Anugul", 20.84, 85.10),
            ("Banarpal", 20.85, 85.22),
            ("Talcher", 20.95, 85.23),
            ("Kaniha", 21.10, 85.08),
            ("Pallahara", 21.43, 85.19),
        ],
    },
    {
        "district_name": "Balangir",
        "code": "OD-BAL",
        "lat": 20.7011,
        "lon": 83.4846,
        "is_lwe": True,
        "blocks_count": 14,
        "gps_count": 285,
        "total_villages": 1794,
        "inhabited_villages": 1764,
        "uninhabited_villages": 30,
        "fra_potential_villages": 1425,
        "fra_non_potential_villages": 339,
        "unsurveyed_villages": 1,
        "forest_fringe_villages": 589,
        "villages_with_forest_land": 1309,
        "total_forest_area_sqkm": 1615.32,
        "potential_fra_area_sqkm": 603.90,
        "potential_ifr_sqkm": 250.85,
        "potential_cfr_sqkm": 353.05,
        "page_number": 10,
        "bbox": (82.68, 20.18, 83.62, 21.08),
        "blocks": [
            ("Bolangir", 20.70, 83.49),
            ("Deogaon", 20.58, 83.35),
            ("Saintala", 20.44, 83.36),
            ("Muribahal", 20.38, 83.09),
        ],
    },
]

# ---------------------------------------------------------------------------
# 2. STATUTORY FRA RULES (FRA 2006 & Rules 2008 / Amendment Rules 2012)
# ---------------------------------------------------------------------------

FRA_RULES_DATA: list[dict[str, Any]] = [
    {
        "rule_code": "FRA-ELIG-FDST",
        "section_reference": "Section 2(c) & Section 4(1)",
        "claim_type": "ALL",
        "title": "Forest Dwelling Scheduled Tribe (FDST) Recognition",
        "description": "Members or community of Scheduled Tribes primarily residing in and depending on forests or forest lands for bona fide livelihood needs prior to 13 December 2005.",
        "is_legal_requirement": True,
        "criteria_json": {"requires_cutoff": True, "cutoff_date": "2005-12-13", "category": "FDST"},
    },
    {
        "rule_code": "FRA-ELIG-OTFD",
        "section_reference": "Section 2(o)",
        "claim_type": "ALL",
        "title": "Other Traditional Forest Dweller (OTFD) 3-Generation Residence",
        "description": "Any member or community who has for at least three generations (75 years) prior to 13 December 2005 primarily resided in and depended on the forest or forest land for bona fide livelihood needs.",
        "is_legal_requirement": True,
        "criteria_json": {"requires_cutoff": True, "requires_three_generations": True, "years": 75, "category": "OTFD"},
    },
    {
        "rule_code": "FRA-IFR-OCCUPATION",
        "section_reference": "Section 3(1)(a) & Section 4(6)",
        "claim_type": "IFR",
        "title": "Individual Forest Rights (Form-A) Occupation & 4 Hectare Ceiling",
        "description": "Right to hold and live in forest land under individual or common occupation for habitation or self-cultivation for livelihood, restricted to actual area under occupation up to a maximum ceiling of 4 hectares.",
        "is_legal_requirement": True,
        "criteria_json": {"max_area_ha": 4.0, "requires_cutoff": True},
    },
    {
        "rule_code": "FRA-CR-NISTAR",
        "section_reference": "Section 3(1)(b), (c), (d)",
        "claim_type": "CR",
        "title": "Community Rights (Form-B): Nistar, MFP & Grazing/Water",
        "description": "Community rights such as nistar, ownership and access to minor forest produce (MFP), fishing/water bodies, grazing, and traditional seasonal resource access.",
        "is_legal_requirement": True,
        "criteria_json": {"form": "Form-B", "requires_gram_sabha_resolution": True},
    },
    {
        "rule_code": "FRA-CFR-MANAGEMENT",
        "section_reference": "Section 3(1)(i) & Section 5",
        "claim_type": "CFR",
        "title": "Community Forest Resource (Form-C) Protect, Regenerate & Conserve",
        "description": "Right to protect, regenerate or conserve or manage any community forest resource which the community has been traditionally protecting and conserving for sustainable use, plus Section 5 conservation duties.",
        "is_legal_requirement": True,
        "criteria_json": {"form": "Form-C", "requires_gram_sabha_resolution": True, "cfr_committee": "Rule 4(1)(e)"},
    },
    {
        "rule_code": "FRA-PVTG-HABITAT",
        "section_reference": "Section 3(1)(e)",
        "claim_type": "CFR",
        "title": "PVTG Habitat & Pre-Agricultural Community Rights",
        "description": "Rights including community tenures of habitat and habitation for primitive tribal groups and pre-agricultural communities.",
        "is_legal_requirement": True,
        "criteria_json": {"priority_facilitation": True, "category": "PVTG"},
    },
    {
        "rule_code": "FRA-CONV-FORESTVILLAGE",
        "section_reference": "Section 3(1)(h)",
        "claim_type": "CR",
        "title": "Conversion of Forest Villages / Unrecorded Settlements",
        "description": "Rights of settlement and conversion of all forest villages, old habitations, unsurveyed villages into revenue villages.",
        "is_legal_requirement": False,
        "criteria_json": {"applies_to_forest_village": True},
    },
    {
        "rule_code": "FRA-PROC-GRAMSABHA",
        "section_reference": "Section 6(1) & Rule 11",
        "claim_type": "ALL",
        "title": "Gram Sabha & FRC Initiation Authority",
        "description": "Gram Sabha is the statutory authority to initiate the process via Forest Rights Committee (FRC), verify claims on site with claimant and forest/revenue officials after notice, and pass resolution.",
        "is_legal_requirement": True,
        "criteria_json": {"stage": "gram_sabha", "field_verification": True},
    },
    {
        "rule_code": "FRA-PROC-NOEVICTION",
        "section_reference": "Section 4(5)",
        "claim_type": "ALL",
        "title": "Protection Against Eviction Until Recognition Complete",
        "description": "No member of a forest dwelling Scheduled Tribe or other traditional forest dweller shall be evicted or removed from forest land under occupation till the recognition and verification procedure is complete.",
        "is_legal_requirement": True,
        "criteria_json": {"safeguard": "no_eviction_during_pendency"},
    },
    {
        "rule_code": "FRA-PROC-REJECTION-REASONS",
        "section_reference": "Rule 12A(3), 12A(6), Rule 13",
        "claim_type": "ALL",
        "title": "No Summary Rejection / Mandatory Reasoned Order & Remand",
        "description": "Neither SDLC nor DLC shall reject a claim merely for lack of formal revenue/forest records when oral/elder statements and physical evidence exist (Rule 13). Reasons must be communicated; missing details require remand to Gram Sabha rather than rejection.",
        "is_legal_requirement": True,
        "criteria_json": {"missing_docs_not_rejection": True, "multi_evidence_rule13": True},
    },
    {
        "rule_code": "FRA-PROC-APPEAL-60D",
        "section_reference": "Section 6(2), 6(4) & Rule 14/15",
        "claim_type": "ALL",
        "title": "60-Day Statutory Appeal Window (SDLC -> DLC)",
        "description": "Any person aggrieved by a resolution of the Gram Sabha may petition SDLC within 60 days; aggrieved by SDLC decision may petition DLC within 60 days. DLC decision is final after opportunity of being heard.",
        "is_legal_requirement": True,
        "criteria_json": {"appeal_window_days": 60},
    },
    {
        "rule_code": "FRA-RULE13-EVIDENCE",
        "section_reference": "Rule 13(1)-(3)",
        "claim_type": "ALL",
        "title": "Permissible Multi-Source Evidence Standards",
        "description": "Public documents, government records, satellite imagery/maps, voter ID/ration cards, house tax receipts, physical structures (wells, bunds, trees), and written statements of elders other than the claimant are valid corroborating evidence (at least two categories per Rule 13).",
        "is_legal_requirement": False,
        "criteria_json": {"min_evidence_items": 2},
    },
]

# ---------------------------------------------------------------------------
# 3. CENTRAL & DA-JGUA GOVERNMENT SCHEMES
# ---------------------------------------------------------------------------

GOVERNMENT_SCHEMES_DATA: list[dict[str, Any]] = [
    {
        "scheme_code": "MGNREGA-FRA-LAND",
        "name": "MGNREGA Land Development & Horticulture on FRA Patta Land",
        "ministry": "Ministry of Rural Development",
        "department": "Rural Development / Panchayati Raj",
        "description": "Individual beneficiary works on forest lands settled under FRA 2006: land levelling, bunding, farm ponds, dug wells, plantation and horticulture.",
        "beneficiary_category": "Individual",
        "applicable_geography": "Pan-India FRA Patta Holders & Rural Villages",
        "eligibility_criteria_json": {"claim_types": ["IFR"], "requires_approved_or_active": True, "requires_cultivation_or_land": True},
        "required_documents_json": ["Approved FRA Title (Patta) / Record of Rights", "MGNREGA Job Card", "Bank/Post Office Account", "Site Estimate"],
        "benefits": "100+ days wage employment + 100% material cost support for individual farm/water assets on FRA patta.",
        "application_procedure": "Submit work demand and Patta copy to Gram Panchayat / Gram Rozgar Sevak for inclusion in Labour Budget.",
        "official_reference": "MoRD Master Circular & DA-JGUA Convergence Guidelines",
    },
    {
        "scheme_code": "PM-KISAN-FRA",
        "name": "PM-KISAN Income Support for Cultivators & Patta Holders",
        "ministry": "Ministry of Agriculture & Farmers Welfare",
        "department": "Agriculture & Revenue",
        "description": "Direct annual income support of Rs. 6,000 in three equal installments to cultivable landholding farmer families including recorded FRA IFR patta holders.",
        "beneficiary_category": "Individual",
        "applicable_geography": "All States/UTs",
        "eligibility_criteria_json": {"claim_types": ["IFR"], "requires_approved": True, "requires_cultivation": True},
        "required_documents_json": ["Approved IFR Title Deed with Survey/RoR", "Aadhaar", "Bank Account seeded with Aadhaar"],
        "benefits": "Rs. 6,000 per year DBT in 3 installments.",
        "application_procedure": "Register through State Revenue/Agriculture nodal officer or PM-KISAN portal with IFR RoR entry.",
        "official_reference": "PM-KISAN Operational Guidelines & MoTA Advisories",
    },
    {
        "scheme_code": "DAJGUA-FRA-CELL",
        "name": "DA-JGUA FRA Cell & Community Forest Resource Management Plan (CFRMP)",
        "ministry": "Ministry of Tribal Affairs",
        "department": "Tribal Welfare & District FRA Cell",
        "description": "Dedicated State & District FRA Cells under Dharti Aaba Janjatiya Gram Utkarsh Abhiyan (DA-JGUA) supporting pending claim disposal, GIS demarcation, RoR mutation, and Rs. 15–25 Lakh per village CFRMP implementation.",
        "beneficiary_category": "Both",
        "applicable_geography": "Tribal Sub-Plan / FRA Potential & Forest Villages",
        "eligibility_criteria_json": {"claim_types": ["IFR", "CR", "CFR"], "supports_pending": True, "supports_cfr": True},
        "required_documents_json": ["Gram Sabha / CFRMC Resolution", "Community Forest Resource Management Plan", "FRC Verification File"],
        "benefits": "Technical assistance for claim disposal, GPS mapping, and up to Rs. 15–25 Lakh/village CFR conservation & livelihood grants.",
        "application_procedure": "Gram Sabha & CFRMC prepare CFRMP with District FRA Cell support for SLC/MoTA sanction.",
        "official_reference": "MoTA Guidelines for Interventions Implemented under DA-JGUA (Oct 2024)",
    },
    {
        "scheme_code": "JJM-HAR-GHAR-JAL",
        "name": "Jal Jeevan Mission (Har Ghar Jal)",
        "ministry": "Ministry of Jal Shakti",
        "department": "Drinking Water & Sanitation",
        "description": "Functional Household Tap Connection (FHTC) at 55 LPCD in rural households, prioritized for PVTG/ST habitations and forest fringe villages.",
        "beneficiary_category": "Village",
        "applicable_geography": "All Rural Habitants & Forest Villages",
        "eligibility_criteria_json": {"claim_types": ["IFR", "CR", "CFR"], "village_level": True},
        "required_documents_json": ["Village Water & Sanitation Committee (VWSC) Action Plan", "Habitation Household Survey", "Source Sustainability Assessment"],
        "benefits": "Piped drinking water supply to every rural & forest settlement household.",
        "application_procedure": "Village VWSC/Gram Sabha submits habitation scheme via District Water & Sanitation Mission.",
        "official_reference": "JJM Operational Guidelines & DA-JGUA Convergence",
    },
    {
        "scheme_code": "NRLM-SHG-LIVELIHOOD",
        "name": "DAY-NRLM / Tribal Women SHG Forest-Based Livelihoods",
        "ministry": "Ministry of Rural Development",
        "department": "Rural Livelihoods (SRLM)",
        "description": "Mobilization of FRA claimant women households into Self Help Groups with Revolving Fund, Community Investment Fund, and NTFP/agri enterprise credit.",
        "beneficiary_category": "Individual",
        "applicable_geography": "Rural & Forest Fringe Villages",
        "eligibility_criteria_json": {"claim_types": ["IFR", "CR", "CFR"]},
        "required_documents_json": ["SHG Membership Resolution", "Household Ration/Identity Proof", "Bank Linkage KYC"],
        "benefits": "Revolving fund, collateral-free SHG bank credit, and value-chain training.",
        "application_procedure": "Enroll via Village Organization (VO) / Cluster Level Federation under State Rural Livelihood Mission.",
        "official_reference": "DAY-NRLM Framework",
    },
    {
        "scheme_code": "TRIFED-VDVK-MSP",
        "name": "Van Dhan Vikas Kendra (VDVK) & MSP for Minor Forest Produce",
        "ministry": "Ministry of Tribal Affairs / TRIFED",
        "department": "Tribal Cooperative Marketing / Forest Livelihoods",
        "description": "Aggregation, primary processing, branding and Minimum Support Price procurement of Minor Forest Produce (MFP) linked to Section 3(1)(c) Community Rights.",
        "beneficiary_category": "Community",
        "applicable_geography": "Tribal & Forest Fringe Villages with MFP Gathering",
        "eligibility_criteria_json": {"claim_types": ["CR", "CFR"], "community_level": True},
        "required_documents_json": ["Gram Sabha / CR / CFR Recognition Record", "Minimum 15-30 Gatherer SHG Cluster List", "VDVK Proposal"],
        "benefits": "Rs. 15 Lakh toolkit/training grant per 300-gatherer VDVK + MSP safety net for MFP.",
        "application_procedure": "Submit VDVK formation proposal via District Nodal Agency (TDCC/ITDA) to State TRIFED office.",
        "official_reference": "PM Janjatiya Vikas Mission (PMJVM) / DA-JGUA",
    },
    {
        "scheme_code": "PMGSY-JANMAN-ROADS",
        "name": "PMGSY / PM-JANMAN All-Weather Connectivity to Unconnected Habitations",
        "ministry": "Ministry of Rural Development",
        "department": "Rural Works / PWD",
        "description": "All-weather rural road connectivity for unconnected tribal and PVTG habitations under FRA Section 3(2) diversion exemptions (up to 1 ha per facility).",
        "beneficiary_category": "Village",
        "applicable_geography": "Forest & Fringe Habitations",
        "eligibility_criteria_json": {"claim_types": ["CR", "CFR"], "village_level": True, "infra_gap": True},
        "required_documents_json": ["Gram Sabha Recommendation under FRA Section 3(2)", "Habitation Population/Connectivity Survey", "GIS Alignment"],
        "benefits": "All-weather road construction linking forest villages to markets, schools and PHCs.",
        "application_procedure": "District PIU / Gram Sabha recommends road corridor using Sec 3(2) public utility clearance.",
        "official_reference": "PMGSY / PM-JANMAN & FRA Section 3(2)",
    },
    {
        "scheme_code": "PMMSY-FISHERIES",
        "name": "Pradhan Mantri Matsya Sampada Yojana (PMMSY) Community Water Bodies",
        "ministry": "Ministry of Fisheries, Animal Husbandry & Dairying",
        "department": "Fisheries",
        "description": "Financial assistance for cage/reservoir aquaculture, pond development, and fishery cooperatives on forest community water bodies recognized under Section 3(1)(b)-(d).",
        "beneficiary_category": "Both",
        "applicable_geography": "Villages near Reservoirs, Forest Streams & Check Dams",
        "eligibility_criteria_json": {"claim_types": ["CR", "CFR"], "water_body_present": True},
        "required_documents_json": ["CR/CFR Fishing Right Proof", "Fishery Cooperative / SHG Registration", "Water Body DPR"],
        "benefits": "40%–60% capital subsidy (60% for ST/Women beneficiaries).",
        "application_procedure": "Apply through District Fisheries Officer with Gram Sabha water-body usage resolution.",
        "official_reference": "DA-JGUA Guidelines Intervention 2 & PMMSY",
    },
    {
        "scheme_code": "NLM-LIVESTOCK",
        "name": "National Livestock Mission (Goatery, Piggery & Backyard Poultry)",
        "ministry": "Ministry of Fisheries, Animal Husbandry & Dairying",
        "department": "Animal Husbandry",
        "description": "Capital subsidy for small ruminant, piggery and backyard poultry units for tribal households and grazing-right holders.",
        "beneficiary_category": "Individual",
        "applicable_geography": "Tribal & Forest Fringe Households",
        "eligibility_criteria_json": {"claim_types": ["IFR", "CR"]},
        "required_documents_json": ["Applicant ID", "FRA Claim / Caste / Residence Proof", "Unit Proposal"],
        "benefits": "Up to 50%–90% cluster/beneficiary subsidy under DA-JGUA livestock convergence.",
        "application_procedure": "Apply through Block Veterinary / Animal Husbandry Officer via UdyamiMitra / District Tribal Cell.",
        "official_reference": "DA-JGUA Animal Husbandry Interventions",
    },
    {
        "scheme_code": "EMRS-TRIBAL-EDUCATION",
        "name": "Eklavya Model Residential Schools (EMRS) & Ashram School Scholarships",
        "ministry": "Ministry of Tribal Affairs",
        "department": "Tribal Education / NESTS",
        "description": "Quality residential education (Class VI–XII) and pre/post-matric scholarships for ST children in forest & tribal blocks.",
        "beneficiary_category": "Individual",
        "applicable_geography": "Blocks with >50% ST or >20,000 ST Population / PVTG Areas",
        "eligibility_criteria_json": {"claim_types": ["IFR", "CR", "CFR"], "st_or_pvtg": True},
        "required_documents_json": ["ST / Community Certificate", "Birth & School Transfer Certificate", "Household Income Proof"],
        "benefits": "Free residential schooling, uniforms, textbooks, nutrition and scholarships.",
        "application_procedure": "Apply through Block Education Officer / State EMRS Society admission portal.",
        "official_reference": "MoTA EMRS & Tribal Hostel Guidelines",
    },
]


def _get_or_create_source(db: Session, title: str, publisher: str, reporting_period: str, notes: str) -> DataSource:
    existing = db.query(DataSource).filter(DataSource.title == title).first()
    if existing:
        return existing
    src = DataSource(
        title=title,
        publisher=publisher,
        publication_date=date(2025, 9, 15) if "MPR" in title else date(2024, 10, 30),
        reporting_period=reporting_period,
        notes=notes,
        verified=True,
    )
    db.add(src)
    db.flush()
    return src


def ingest_mpr_july_2025(db: Session) -> dict[str, int]:
    """Idempotently ingest all 21 reporting states + TOTAL + 12 remark states/UTs from MPR July 2025.pdf."""
    src = _get_or_create_source(
        db,
        title="MPR July 2025 (MoTA Monthly Progress Report as on 31.07.2025)",
        publisher="Ministry of Tribal Affairs, Government of India",
        reporting_period="Up to 31.07.2025",
        notes="Official Monthly Progress Report ID No. 23011/3/2016-FRA dated 15 September 2025. Includes Annex-I, Annex-II(A/B), Annex-III (LWE), and 12 Remark-Only States/UTs.",
    )

    states_created = 0
    mpr_created = 0
    stats_created = 0

    for name, meta in STATE_META.items():
        st = db.query(State).filter(State.name == name).first()
        if not st:
            st = State(
                code=meta["code"],
                name=name,
                centroid_lat=meta["lat"],
                centroid_lon=meta["lon"],
            )
            db.add(st)
            db.flush()
            states_created += 1
        elif st.centroid_lat is None:
            st.centroid_lat = meta["lat"]
            st.centroid_lon = meta["lon"]

    july_date = date(2025, 7, 31)
    june_date = date(2025, 6, 30)

    for row in MPR_JULY_2025_STATES:
        state_obj = db.query(State).filter(State.name == row["state"]).first()
        existing_mpr = (
            db.query(MprStateReport)
            .filter(
                MprStateReport.state_name_reported == row["state"],
                MprStateReport.report_date == july_date,
                MprStateReport.is_total_row.is_(False),
            )
            .first()
        )
        if not existing_mpr:
            r = row["readiness"]
            gs = row["gs"]
            sdlc = row["sdlc"]
            dlc = row["dlc"]
            acres = row["acres"]
            ha = row["ha"]
            rej = row["rej"]
            mpr = MprStateReport(
                state_id=state_obj.id if state_obj else None,
                state_name_reported=row["state"],
                reporting_period="2025-07-31",
                report_date=july_date,
                annexure_ref="Page 3, Annex-I, Annex-II(A/B), Annex-III",
                page_number=3,
                serial_no=row["sno"],
                nodal_officer_appointed=r[0],
                sdlc_formed=r[1],
                dlc_formed=r[2],
                slmc_formed=r[3],
                act_translated=r[4],
                awareness_training=r[5],
                frc_constituted=r[6],
                ifr_claims_received=row["rec_ind"],
                cr_claims_received=row["rec_com"],
                total_claims_received=row["rec_tot"],
                claims_received_current_month=row["rec_cur"],
                gs_recommended_ifr=gs[0],
                gs_recommended_cr=gs[1],
                gs_recommended_total=gs[2],
                sdlc_recommended_ifr=sdlc[0],
                sdlc_recommended_cr=sdlc[1],
                sdlc_recommended_total=sdlc[2],
                dlc_approved_ifr=dlc[0],
                dlc_approved_cr=dlc[1],
                dlc_approved_total=dlc[2],
                ifr_titles_distributed=row["tit_ind"],
                cr_titles_distributed=row["tit_com"],
                total_titles_distributed=row["tit_tot"],
                titles_distributed_current_month=row["tit_cur"],
                ifr_land_acres=acres[0],
                cr_land_acres=acres[1],
                total_land_acres=acres[2],
                ifr_land_ha=ha[0],
                cr_land_ha=ha[1],
                total_land_ha=ha[2],
                ifr_rejected=rej[0],
                cr_rejected=rej[1],
                total_rejected=rej[2],
                total_disposed=row["disp"],
                pct_disposed=row["pct_disp"],
                pct_titles_distributed=row["pct_tit"],
                is_lwe_state=bool(STATE_META[row["state"]]["lwe"]),
                is_total_row=False,
                remarks=row.get("remarks"),
                source_id=src.id,
            )
            db.add(mpr)
            mpr_created += 1

        # Ingest July 31 and June 30 official snapshots into fra_statistics for trends
        for snap_date, rec_ind, rec_com, rec_tot, tit_ind, tit_com, tit_tot, rej_tot, ha_tot, ref in [
            (
                june_date,
                row["rec_june"][0], row["rec_june"][1], row["rec_june"][2],
                row["tit_june"][0], row["tit_june"][1], row["tit_june"][2],
                row["rej"][2],
                row["ha"][2],
                f"MPR Annex-II(A) 30.06.2025 :: {row['state']}",
            ),
            (
                july_date,
                row["rec_ind"], row["rec_com"], row["rec_tot"],
                row["tit_ind"], row["tit_com"], row["tit_tot"],
                row["rej"][2],
                row["ha"][2],
                f"MPR Page 3 & Annex-I/II(B) 31.07.2025 :: {row['state']}",
            ),
        ]:
            exists_stat = (
                db.query(FraStatistics)
                .filter(
                    FraStatistics.state_id == state_obj.id,
                    FraStatistics.district_id.is_(None),
                    FraStatistics.report_date == snap_date,
                )
                .first()
            )
            if not exists_stat:
                disposed_approx = row["disp"] if snap_date == july_date else (tit_tot + (rej_tot or 0))
                pending_val = max(0, rec_tot - disposed_approx) if rec_tot is not None else None
                db.add(
                    FraStatistics(
                        state_id=state_obj.id,
                        report_date=snap_date,
                        claims_received=rec_tot,
                        claims_approved=tit_tot,
                        claims_pending=pending_val,
                        claims_rejected=rej_tot if snap_date == july_date else None,
                        ifr_claims=rec_ind,
                        cr_claims=rec_com,
                        cfr_claims=None,  # Official MPR combines Community claims (CR+CFR) as "Community"
                        forest_area_ha=ha_tot,
                        source_id=src.id,
                        source_row_reference=ref,
                    )
                )
                stats_created += 1

        # State centroid GIS point
        exists_pt = (
            db.query(GisFeature)
            .filter(GisFeature.feature_type == "state_centroid", GisFeature.state_id == state_obj.id)
            .first()
        )
        if not exists_pt and state_obj.centroid_lon and state_obj.centroid_lat:
            db.add(
                GisFeature(
                    feature_type="state_centroid",
                    name=state_obj.name,
                    state_id=state_obj.id,
                    area_ha=row["ha"][2],
                    properties_json={
                        "total_claims_received": row["rec_tot"],
                        "total_titles_distributed": row["tit_tot"],
                        "pct_disposed": row["pct_disp"],
                        "is_lwe": bool(STATE_META[row["state"]]["lwe"]),
                    },
                    geom=WKTElement(f"POINT({state_obj.centroid_lon} {state_obj.centroid_lat})", srid=4326),
                    data_origin="official_mpr_centroid",
                    source_id=src.id,
                )
            )

    # Official National TOTAL row
    total_exists = (
        db.query(MprStateReport)
        .filter(MprStateReport.report_date == july_date, MprStateReport.is_total_row.is_(True))
        .first()
    )
    if not total_exists:
        db.add(
            MprStateReport(
                state_id=None,
                state_name_reported="TOTAL",
                reporting_period="2025-07-31",
                report_date=july_date,
                annexure_ref="Page 3, Annex-I, Annex-II(A/B)",
                page_number=3,
                serial_no=99,
                ifr_claims_received=4943662,
                cr_claims_received=212428,
                total_claims_received=5156090,
                claims_received_current_month=2793,
                gs_recommended_ifr=3636848,
                gs_recommended_cr=145817,
                gs_recommended_total=3782665,
                sdlc_recommended_ifr=3017920,
                sdlc_recommended_cr=138733,
                sdlc_recommended_total=3156658,
                dlc_approved_ifr=2350856,
                dlc_approved_cr=124372,
                dlc_approved_total=2475228,
                ifr_titles_distributed=2391199,
                cr_titles_distributed=121863,
                total_titles_distributed=2513062,
                titles_distributed_current_month=718,
                ifr_land_acres=5076618.04,
                cr_land_acres=18226536.98,
                total_land_acres=23303155.02,
                ifr_land_ha=2054436.0,
                cr_land_ha=7376024.0,
                total_land_ha=9430461.0,
                ifr_rejected=1820216,
                cr_rejected=53158,
                total_rejected=1873374,
                total_disposed=4386436,
                pct_disposed=85.07,
                pct_titles_distributed=48.74,
                is_total_row=True,
                remarks="All-India Total across 21 reporting states as on 31.07.2025.",
                source_id=src.id,
            )
        )
        mpr_created += 1

    # 12 Remark-only States / UTs
    for rem in MPR_REMARK_STATES:
        state_obj = db.query(State).filter(State.name == rem["state"]).first()
        exists_rem = (
            db.query(MprStateReport)
            .filter(
                MprStateReport.state_name_reported == rem["state"],
                MprStateReport.report_date == july_date,
            )
            .first()
        )
        if not exists_rem:
            db.add(
                MprStateReport(
                    state_id=state_obj.id if state_obj else None,
                    state_name_reported=rem["state"],
                    reporting_period="2025-07-31",
                    report_date=july_date,
                    annexure_ref="Annex-I Remarks (Pages 5-6)",
                    page_number=5 if rem["sno"] <= 6 else 6,
                    serial_no=rem["sno"],
                    is_total_row=False,
                    remarks=rem["remarks"],
                    source_id=src.id,
                )
            )
            mpr_created += 1

    db.flush()
    return {"states": states_created, "mpr_rows": mpr_created, "stats_rows": stats_created}


def ingest_odisha_fact_sheets(db: Session) -> dict[str, int]:
    """Ingest Angul & Balangir District Fact Sheets + verified block names & graticule boundaries."""
    odisha = db.query(State).filter(State.name == "Odisha").first()
    if not odisha:
        return {"districts": 0, "blocks": 0, "fact_sheets": 0}

    src = _get_or_create_source(
        db,
        title="FRA Atlas of Odisha — Angul & Balangir District Fact Sheets",
        publisher="Scheduled Tribes & Scheduled Castes Development Department, Govt. of Odisha",
        reporting_period="Official District Fact Sheet Baseline",
        notes="Extracted from 1.Angul_FRA_Atlas_0.pdf (pp. 8-9) and 2. Bolangir_FRA_Atlas.pdf (pp. 10-11).",
    )

    districts_created = 0
    blocks_created = 0
    sheets_created = 0

    for item in ODISHA_FACT_SHEETS:
        minx, miny, maxx, maxy = item["bbox"]
        wkt_poly = (
            f"MULTIPOLYGON((({minx} {miny}, {maxx} {miny}, {maxx} {maxy}, {minx} {maxy}, {minx} {miny})))"
        )
        dist = (
            db.query(District)
            .filter(District.state_id == odisha.id, District.name == item["district_name"])
            .first()
        )
        if not dist:
            dist = District(
                state_id=odisha.id,
                code=item["code"],
                name=item["district_name"],
                centroid_lat=item["lat"],
                centroid_lon=item["lon"],
                forest_area_ha=round(item["total_forest_area_sqkm"] * 100.0, 2),
                is_lwe=item["is_lwe"],
                fra_potential_villages=item["fra_potential_villages"],
                potential_ifr_sqkm=item["potential_ifr_sqkm"],
                potential_cfr_sqkm=item["potential_cfr_sqkm"],
                boundary=WKTElement(wkt_poly, srid=4326),
            )
            db.add(dist)
            db.flush()
            districts_created += 1

        fs_exists = db.query(DistrictFactSheet).filter(DistrictFactSheet.district_id == dist.id).first()
        if not fs_exists:
            db.add(
                DistrictFactSheet(
                    state_id=odisha.id,
                    district_id=dist.id,
                    blocks_count=item["blocks_count"],
                    gps_count=item["gps_count"],
                    total_villages=item["total_villages"],
                    inhabited_villages=item["inhabited_villages"],
                    uninhabited_villages=item["uninhabited_villages"],
                    fra_potential_villages=item["fra_potential_villages"],
                    fra_non_potential_villages=item["fra_non_potential_villages"],
                    unsurveyed_villages=item["unsurveyed_villages"],
                    forest_fringe_villages=item["forest_fringe_villages"],
                    villages_with_forest_land=item["villages_with_forest_land"],
                    total_forest_area_sqkm=item["total_forest_area_sqkm"],
                    potential_fra_area_sqkm=item["potential_fra_area_sqkm"],
                    potential_ifr_sqkm=item["potential_ifr_sqkm"],
                    potential_cfr_sqkm=item["potential_cfr_sqkm"],
                    page_number=item["page_number"],
                    source_id=src.id,
                )
            )
            sheets_created += 1

        # Add District forest-cover GIS extent summary derived from official fact sheet graticule
        gis_exists = (
            db.query(GisFeature)
            .filter(GisFeature.feature_type == "forest_cover", GisFeature.district_id == dist.id)
            .first()
        )
        if not gis_exists:
            db.add(
                GisFeature(
                    feature_type="forest_cover",
                    name=f"{item['district_name']} Forest & FRA Potential Zone (Map Graticule Extent)",
                    state_id=odisha.id,
                    district_id=dist.id,
                    area_ha=round(item["total_forest_area_sqkm"] * 100.0, 2),
                    properties_json={
                        "source_pdf": f"FRA Atlas Odisha Page {item['page_number']}",
                        "total_forest_sqkm": item["total_forest_area_sqkm"],
                        "potential_fra_sqkm": item["potential_fra_area_sqkm"],
                        "potential_ifr_sqkm": item["potential_ifr_sqkm"],
                        "potential_cfr_sqkm": item["potential_cfr_sqkm"],
                        "geometry_note": "Approximate bounding extent from official atlas map graticule",
                    },
                    geom=WKTElement(wkt_poly, srid=4326),
                    data_origin="official_fact_sheet_extent",
                    source_id=src.id,
                )
            )

        for bname, blat, blon in item["blocks"]:
            blk = (
                db.query(Block)
                .filter(Block.district_id == dist.id, Block.name == bname)
                .first()
            )
            if not blk:
                blk = Block(
                    district_id=dist.id,
                    name=bname,
                    centroid_lat=blat,
                    centroid_lon=blon,
                )
                db.add(blk)
                db.flush()
                blocks_created += 1

    db.flush()
    return {"districts": districts_created, "blocks": blocks_created, "fact_sheets": sheets_created}


def ingest_rules_and_schemes(db: Session) -> dict[str, int]:
    rules_created = 0
    schemes_created = 0

    for r in FRA_RULES_DATA:
        if not db.query(FraRuleDefinition).filter(FraRuleDefinition.rule_code == r["rule_code"]).first():
            db.add(FraRuleDefinition(**r))
            rules_created += 1

    for s in GOVERNMENT_SCHEMES_DATA:
        if not db.query(GovernmentScheme).filter(GovernmentScheme.scheme_code == s["scheme_code"]).first():
            db.add(GovernmentScheme(**s))
            schemes_created += 1

    db.flush()
    return {"rules": rules_created, "schemes": schemes_created}


def ingest_default_users(db: Session) -> int:
    odisha = db.query(State).filter(State.name == "Odisha").first()
    angul = (
        db.query(District).filter(District.name == "Angul", District.state_id == odisha.id).first()
        if odisha
        else None
    )
    talcher = (
        db.query(Block).filter(Block.name == "Talcher", Block.district_id == angul.id).first()
        if angul
        else None
    )

    users = [
        {
            "username": "admin",
            "email": "admin@fraatlas.gov.in",
            "full_name": "FRA System Administrator",
            "password": "FraAdmin@2025",
            "role": "super_admin",
            "designation": "National System Administrator",
            "department": "Ministry of Tribal Affairs",
        },
        {
            "username": "state_odisha",
            "email": "slmc.odisha@fraatlas.gov.in",
            "full_name": "Odisha State FRA Nodal Officer",
            "password": "FraState@2025",
            "role": "state_admin",
            "designation": "State Nodal Officer (SLMC)",
            "department": "ST & SC Development Dept., Odisha",
            "assigned_state_id": odisha.id if odisha else None,
        },
        {
            "username": "district_angul",
            "email": "dlc.angul@fraatlas.gov.in",
            "full_name": "Angul District DLC Officer",
            "password": "FraDistrict@2025",
            "role": "district_officer",
            "designation": "Collectorate DLC Nodal Officer",
            "department": "District Welfare Office, Angul",
            "assigned_state_id": odisha.id if odisha else None,
            "assigned_district_id": angul.id if angul else None,
        },
        {
            "username": "block_talcher",
            "email": "sdlc.talcher@fraatlas.gov.in",
            "full_name": "Talcher Block SDLC Verifier",
            "password": "FraBlock@2025",
            "role": "block_officer",
            "designation": "SDLC / Block Verification Officer",
            "department": "Sub-Divisional Level Committee, Talcher",
            "assigned_state_id": odisha.id if odisha else None,
            "assigned_district_id": angul.id if angul else None,
            "assigned_block_id": talcher.id if talcher else None,
        },
        {
            "username": "gramsabha_user",
            "email": "frc.village@fraatlas.gov.in",
            "full_name": "Gram Sabha FRC Secretary",
            "password": "FraFrc@2025",
            "role": "gram_sabha_user",
            "designation": "Forest Rights Committee Secretary",
            "department": "Gram Sabha FRC",
            "assigned_state_id": odisha.id if odisha else None,
            "assigned_district_id": angul.id if angul else None,
            "assigned_block_id": talcher.id if talcher else None,
        },
        {
            "username": "viewer",
            "email": "viewer@fraatlas.gov.in",
            "full_name": "Public Policy Analyst (Read-Only)",
            "password": "FraViewer@2025",
            "role": "readonly_user",
            "designation": "Monitoring & Evaluation Analyst",
            "department": "Policy Review Cell",
        },
    ]

    created = 0
    for u in users:
        existing = db.query(User).filter(User.username == u["username"]).first()
        if not existing:
            db.add(
                User(
                    username=u["username"],
                    email=u["email"],
                    full_name=u["full_name"],
                    hashed_password=hash_password(u["password"]),
                    role=u["role"],
                    designation=u["designation"],
                    department=u["department"],
                    assigned_state_id=u.get("assigned_state_id"),
                    assigned_district_id=u.get("assigned_district_id"),
                    assigned_block_id=u.get("assigned_block_id"),
                )
            )
            created += 1

    db.flush()
    return created


def ingest_all(db: Session) -> dict[str, Any]:
    """Run full idempotent dataset & reference ingestion."""
    mpr_res = ingest_mpr_july_2025(db)
    od_res = ingest_odisha_fact_sheets(db)
    rs_res = ingest_rules_and_schemes(db)
    u_res = ingest_default_users(db)

    # Create welcome notification only once if notifications table is empty
    if db.query(Notification).count() == 0:
        db.add(
            Notification(
                user_id=None,
                title="Official MPR July 2025 & Odisha Fact Sheets Loaded",
                message=(
                    "Ingested 21 reporting states + 12 remark states/UTs from MoTA MPR (as on 31.07.2025), "
                    "Odisha Angul & Balangir Fact Sheets, 12 statutory FRA rules, and 10 convergence schemes."
                ),
                category="system",
                entity_type="mpr_report",
            )
        )

    db.commit()
    return {
        "mpr": mpr_res,
        "odisha_fact_sheets": od_res,
        "rules_and_schemes": rs_res,
        "users_created": u_res,
    }
