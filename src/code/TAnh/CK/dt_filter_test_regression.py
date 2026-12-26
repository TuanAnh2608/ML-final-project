"""
Pipeline tiền xử lý dữ liệu hợp nhất (3 giai đoạn khép kín, chống rò rỉ dữ liệu)
cho bài toán phân loại 3 mức lương lập trình viên Stack Overflow (Low / Mid / High)
trên toàn thế giới.

Cập nhật:
- Bắt buộc nạp file World Bank FY27 (world_bank_income_fy27.csv).
- Lọc Country theo ngưỡng tỷ lệ 0.8% (COUNTRY_MIN_FREQ = 0.008) CHỈ trên tập Train;
  các quốc gia còn lại tách thành 2 nhóm: Other_HighIncome và Other.
- Chia nhãn Low / Mid / High (0 / 1 / 2) theo phân vị 33.3% / 66.7% CHUNG TOÀN THẾ GIỚI
  CHỈ trên y_train_raw, rồi áp sang cả Train và Test.
- Bỏ ràng buộc WorkExp <= YearsCode (hỗ trợ trường hợp chuyển ngành).
- Chỉ giữ cận dưới lương (SALARY_MIN_USD = 3_000.0), không cắt cận trên.
- ĐÃ LOẠI BỎ TRIỆT ĐỂ 8 biến đếm *_count (tránh đa cộng tuyến / trùng lặp thông tin
  với Multi-hot); xuất 1 bộ sạch duy nhất gồm unscaled, scaled, PCA và LDA.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency, ks_2samp
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import PCA
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

# ==============================================================================
# CẤU HÌNH ĐƯỜNG DẪN & THAM SỐ
# ==============================================================================
RAW_INPUT_PATH = Path("./src/datasets/results.csv")
WORLD_BANK_CSV_PATH = Path("./src/datasets/world_bank_income_fy27.csv")

TEST_SIZE = 0.3  # Đổi thành 0.2 (80/20), 0.3 (70/30), hoặc 0.4 (60/40)
RANDOM_STATE = 42

COUNTRY_MIN_FREQ = 0.008  # 0.8% số mẫu tập Train (co giãn nhất quán theo tỷ lệ chia)
LANG_MIN_FREQ = 0.03  # 3% số mẫu tập Train cho LanguageHaveWorkedWith

SALARY_MIN_USD = 3_000.0  # Chỉ giữ cận dưới chặn lỗi nhập liệu; không trim cận trên
SALARY_MAX_USD = 1_000_000.0

TOOL_COUNT_CLIP_MAX = 50
DROP_MISSING_WORKEXP = True  # True: 18-24 khuyết -> 0, xóa phần còn lại

ENABLE_PCA_LDA = False
PCA_VARIANCE_RATIO = 0.95
LDA_N_COMPONENTS = 2  # Tối đa C - 1 = 2 cho bài toán 3 lớp

SPLIT_TAG = f"{(round((1 - TEST_SIZE) * 100))}{(round(TEST_SIZE * 100))}"
OUTPUT_DIR = Path(f"./src/datasets/v2_{SPLIT_TAG}")

# ==============================================================================
# DANH SÁCH CỘT & TOÀN BỘ MAPPING
# ==============================================================================
MULTI_SELECT_COLS = [
    "LanguageHaveWorkedWith",
    "DatabaseHaveWorkedWith",
    "PlatformHaveWorkedWith",
    "WebframeHaveWorkedWith",
    "DevEnvsHaveWorkedWith",
    "OfficeStackAsyncHaveWorkedWith",
    "OpSysProfessional use",
    "AIModelsHaveWorkedWith",
]

BASE_FEATURE_COLS = [
    "Country",
    "Age",
    "EdLevel",
    "DevType",
    "OrgSize",
    "ICorPM",
    "RemoteWork",
    "PurchaseInfluence",
    "Industry",
    "YearsCode",
    "WorkExp",
    "ToolCountWork",
    "AISelect",
]

FILTER_ONLY_COLS = ["MainBranch", "Employment"]
TARGET_RAW_COL = "ConvertedCompYearly"

# Đổi tên nước chuẩn hóa từ Stack Overflow để khớp với world_bank_income_fy27.csv
COUNTRY_REPLACE = {
    "United States of America": "United States",
    "United Kingdom of Great Britain and Northern Ireland": "United Kingdom",
    "Russian Federation": "Russia",
    "Iran, Islamic Republic of...": "Iran",
    "Republic of Korea": "South Korea",
    "Viet Nam": "Vietnam",
    "Venezuela, Bolivarian Republic of...": "Venezuela",
    "Hong Kong (S.A.R.)": "Hong Kong",
    "Republic of Moldova": "Moldova",
    "Congo, Republic of the...": "Congo",
    "Democratic Republic of the Congo": "DR Congo",
    "United Republic of Tanzania": "Tanzania",
    "Lao People's Democratic Republic": "Laos",
    "Turkey": "Turkiye",
    "Republic of North Macedonia": "North Macedonia",
    "Saint Lucia": "St. Lucia",
    "Yemen": "Yemen, Rep.",
    "Palestine": "West Bank and Gaza",
    "Côte d'Ivoire": "Cote d'Ivoire",
    "Democratic People's Republic of Korea": "Korea, Dem. People's Rep.",
    "North Korea": "Korea, Dem. People's Rep.",
    "Micronesia, Federated States of...": "Micronesia, Fed. Sts.",
    "Somalia": "Somalia, Fed. Rep.",
    "Libyan Arab Jamahiriya": "Libya",
    "Gambia": "Gambia, The",
}

AGE_REPLACE: dict[str, str] = {}
AGE_MAP: dict[str, float] = {
    "Under 18 years old": 16.0,
    "18-24 years old": 21.0,
    "25-34 years old": 29.5,
    "35-44 years old": 39.5,
    "45-54 years old": 49.5,
    "55-64 years old": 59.5,
    "65 years or older": 70.0,
}
AGE_MAX_YEARS_CODE: dict[str, float] = {
    "Under 18 years old": 18.0,
    "18-24 years old": 24.0,
    "25-34 years old": 34.0,
    "35-44 years old": 44.0,
    "45-54 years old": 54.0,
    "55-64 years old": 64.0,
    "65 years or older": 80.0,
}
AGE_MAX_WORK_EXP: dict[str, float] = {
    "Under 18 years old": 6.0,
    "18-24 years old": 12.0,
    "25-34 years old": 22.0,
    "35-44 years old": 32.0,
    "45-54 years old": 42.0,
    "55-64 years old": 52.0,
    "65 years or older": 65.0,
}

# --- OrgSize ("I don’t know" -> NaN, điền Median ở Giai đoạn C) ---
ORG_MAP: dict[str, float] = {
    "Less than 20 employees": 0.0,
    "20 to 99 employees": 1.0,
    "100 to 499 employees": 2.0,
    "500 to 999 employees": 3.0,
    "1,000 to 4,999 employees": 4.0,
    "5,000 to 9,999 employees": 5.0,
    "10,000 or more employees": 6.0,
}

# --- ICorPM (NaN điền Mode ở Giai đoạn C) ---
ICORPM_MAP: dict[str, float] = {
    "Individual contributor": 0.0,
    "People manager": 1.0,
}

# --- RemoteWork ---
REMOTE_MAP: dict[str, str] = {
    "Remote": "Remote",
    "Hybrid (some remote, leans heavy to in-person)": "Hybrid_InPerson",
    "Hybrid (some in-person, leans heavy to flexibility)": "Hybrid_Flexible",
    "In-person": "InPerson",
    "Your choice (very flexible, you can come in when you want or just as needed)": "Flexible",
}

# --- PurchaseInfluence ---
PURCHASE_LABEL_MAP: dict[str, str] = {
    "No": "No",
    "Yes, I endorsed a tool that was ultimately not purchased or used at my organization": "Endorsed_NotUsed",
    "Yes, I endorsed a tool that was open-source and is currently used by more than just myself but no purchase was made": "Endorsed_OpenSource",
    "Yes, I influenced the purchase of a tool that more than five colleagues use but it is not a substantial addition to the tech stack": "Influenced_SmallTool",
    "Yes, I influenced the purchase of a substantial addition to the tech stack": "Influenced_Substantial",
}

# --- DevType ---
DEV_MAP: dict[str, str] = {
    "Developer, full-stack": "Full-stack",
    "Developer, back-end": "Back-end",
    "Developer, front-end": "Front-end",
    "Developer, mobile": "Mobile",
    "Developer, desktop or enterprise applications": "Desktop/Enterprise",
    "Developer, embedded applications or devices": "Embedded",
    "Architect, software or solutions": "Architect",
    "Engineering manager": "Management",
    "Senior executive (C-suite, VP, etc.)": "Management",
    "Project manager": "Management",
    "Product manager": "Management",
    "Founder, technology or otherwise": "Management",
    "DevOps engineer or professional": "DevOps/Infra",
    "Cloud infrastructure engineer": "DevOps/Infra",
    "System administrator": "DevOps/Infra",
    "Database administrator or engineer": "DevOps/Infra",
    "Data engineer": "Data/AI",
    "AI/ML engineer": "Data/AI",
    "Data scientist": "Data/AI",
    "Applied scientist": "Data/AI",
    "Developer, AI apps or physical AI": "Data/AI",
    "Data or business analyst": "Data/AI",
}

DEVTYPE_DROP_VALUES = {"Student", "Academic researcher", "Retired"}

# --- Industry ---
INDUSTRY_MAP: dict[str, str] = {
    "Software Development": "Software",
    "Fintech": "Finance",
    "Banking/Financial Services": "Finance",
    "Insurance": "Finance",
    "Internet, Telecomm or Information Services": "Internet/IT",
    "Computer Systems Design and Services": "Internet/IT",
    "Healthcare": "Healthcare",
    "Manufacturing": "Manufacturing/Energy",
    "Energy": "Manufacturing/Energy",
    "Government": "Public/Education",
    "Higher Education": "Public/Education",
    "Retail and Consumer Services": "Retail",
    "Transportation, or Supply Chain": "Transport",
    "Media & Advertising Services": "Media",
    "Other:": "Other",
}

# --- AISelect ---
AI_SELECT_MAP: dict[str, str] = {
    "No, and I don't plan to": "No_NoPlan",
    "No, but I plan to soon": "No_PlanSoon",
    "Yes, I use AI tools monthly or infrequently": "Monthly",
    "Yes, I use AI tools weekly": "Weekly",
    "Yes, I use AI tools daily": "Daily",
}

# --- Multi-select groups ---
DB_GROUPS: dict[str, set[str]] = {
    "DB_PostgreSQL": {"PostgreSQL"},
    "DB_MySQL_Family": {"MySQL", "MariaDB"},
    "DB_SQLite": {"SQLite"},
    "DB_SQL_Enterprise": {"Microsoft SQL Server", "Oracle", "IBM DB2"},
    "DB_Redis": {"Redis"},
    "DB_MongoDB": {"MongoDB"},
    "DB_Elasticsearch": {"Elasticsearch"},
    "DB_Cloud_NoSQL_BaaS": {
        "Dynamodb",
        "Cosmos DB",
        "Supabase",
        "Cloud Firestore",
        "Firebase Realtime Database",
    },
    "DB_DataWarehouse_OLAP": {
        "BigQuery",
        "Snowflake",
        "InfluxDB",
        "Databricks SQL",
        "DuckDB",
        "Clickhouse",
        "Amazon Redshift",
    },
    "DB_Other_Niche": {
        "H2",
        "Microsoft Access",
        "Cassandra",
        "Valkey",
        "Neo4J",
        "Cockroachdb",
        "Pocketbase",
        "Datomic",
    },
}

PLAT_GROUPS: dict[str, set[str]] = {
    "Plat_Docker": {"Docker"},
    "Plat_npm": {"npm"},
    "Plat_AWS": {"Amazon Web Services (AWS)"},
    "Plat_Azure_GCP": {"Microsoft Azure", "Google Cloud"},
    "Plat_Kubernetes": {"Kubernetes"},
    "Plat_IaC_Observability": {
        "Terraform",
        "Prometheus",
        "Ansible",
        "Podman",
        "Datadog",
        "Splunk",
        "New Relic",
    },
    "Plat_Cloudflare_PaaS": {
        "Cloudflare",
        "Firebase",
        "Digital Ocean",
        "Vercel",
        "Netlify",
        "Heroku",
        "Supabase",
        "Railway",
    },
    "Plat_JS_Modern_Build": {"Vite", "Yarn", "Webpack", "pnpm", "Bun"},
    "Plat_Pip_Python": {"Pip", "Poetry"},
    "Plat_Compiled_Build": {
        "NuGet",
        "Make",
        "Maven (build tool)",
        "Gradle",
        "Cargo",
        "MSBuild",
        "Composer",
        "Ninja",
    },
    "Plat_OS_PkgManager": {"Homebrew", "APT", "Chocolatey", "Pacman"},
    "Plat_Other_Niche": {"IBM Cloud", "Yandex Cloud"},
}

WEB_GROUPS: dict[str, set[str]] = {
    "Web_NodeJS": {"Node.js"},
    "Web_React": {"React"},
    "Web_NextJS": {"Next.js"},
    "Web_Frontend_SPA": {"Angular", "Vue.js", "Svelte", "Nuxt.js", "Astro"},
    "Web_Backend_JS_Node": {"Express", "NestJS", "Deno", "Fastify"},
    "Web_DotNet": {"ASP.NET Core", "ASP.NET", "Blazor"},
    "Web_SpringBoot": {"Spring Boot"},
    "Web_Python": {"FastAPI", "Flask", "Django"},
    "Web_jQuery_Legacy": {"jQuery", "AngularJS"},
    "Web_PHP_CMS": {"WordPress", "Laravel", "Symfony", "Drupal"},
    "Web_Other_Backend": {"Ruby on Rails", "Phoenix", "Axum"},
}

IDE_GROUPS: dict[str, set[str]] = {
    "IDE_VSCode": {"Visual Studio Code"},
    "IDE_VisualStudio": {"Visual Studio"},
    "IDE_IntelliJ": {"IntelliJ IDEA"},
    "IDE_NotepadPlusPlus": {"Notepad++"},
    "IDE_Vim_Neovim": {"Vim", "Neovim"},
    "IDE_Cursor": {"Cursor"},
    "IDE_JetBrains_Other": {
        "PyCharm",
        "Rider",
        "WebStorm",
        "PhpStorm",
        "RustRover",
    },
    "IDE_Mobile": {"Android Studio", "Xcode"},
    "IDE_Data_Notebook": {"Jupyter Notebook/JupyterLab"},
    "IDE_AI_Emerging": {
        "Claude Code",
        "Windsurf",
        "Cline and/or Roo",
        "Lovable.dev",
        "Aider",
        "Bolt",
        "Trae",
    },
    "IDE_Lightweight_Other": {
        "Nano",
        "Sublime Text",
        "Zed",
        "Eclipse",
        "VSCodium",
    },
}

OFFICE_GROUPS: dict[str, set[str]] = {
    "Office_GitHub": {"GitHub"},
    "Office_Jira_Confluence": {"Jira", "Confluence"},
    "Office_GitLab": {"GitLab"},
    "Office_Markdown": {"Markdown File"},
    "Office_Azure_EnterprisePM": {
        "Azure Devops",
        "Redmine",
        "Microsoft Planner",
        "YouTrack",
    },
    "Office_Knowledge_Notes": {
        "Notion",
        "Obsidian",
        "Wikis",
        "Google Colab",
        "Doxygen",
    },
    "Office_Visual_Workspace": {
        "Miro",
        "Google Workspace",
        "Lucid (includes Lucidchart)",
    },
    "Office_Agile_LightPM": {
        "Trello",
        "Asana",
        "Linear",
        "Clickup",
        "Monday.com",
        "Stack Overflow for Teams",
        "Airtable",
        "Coda",
    },
}

OS_GROUPS: dict[str, set[str]] = {
    "OS_Windows": {"Windows"},
    "OS_MacOS": {"MacOS"},
    "OS_Ubuntu": {"Ubuntu"},
    "OS_WSL": {"Windows Subsystem for Linux (WSL)"},
    "OS_Linux_General": {"Linux (non-WSL)", "Debian"},
    "OS_Linux_Enterprise": {"Red Hat"},
    "OS_Mobile": {"iOS", "Android", "iPadOS"},
    "OS_Linux_PowerUser_Other": {
        "Arch",
        "Fedora",
        "NixOS",
        "Pop!_OS",
        "ChromeOS",
    },
}

AI_GROUPS: dict[str, set[str]] = {
    "AI_OpenAI_Chat": {"openAI GPT (chatbot models)"},
    "AI_Claude_Sonnet": {"Anthropic: Claude Sonnet"},
    "AI_OpenAI_Reasoning": {"openAI Reasoning models"},
    "AI_Gemini_Family": {
        "Gemini (Flash general purpose models)",
        "Gemini (Pro Reasoning models)",
    },
    "AI_OpenAI_Image": {"openAI Image generating models"},
    "AI_OpenWeights": {
        "DeepSeek (R- Reasoning models)",
        "Meta Llama (all models)",
        "DeepSeek (V- General purpose models)",
        "Mistral AI models",
        "Microsoft Phi-4 models",
        "Alibaba Cloud Qwen models",
    },
    "AI_Specialized_Niche": {
        "X Grok models",
        "Perplexity Sonar models",
        "Amazon Titan models",
        "Cohere: Command A",
        "Reka (Flash 3 or other Reka models)",
    },
}


# ==============================================================================
# HÀM HỖ TRỢ
# ==============================================================================
def sanitize_name(raw: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9]+", "_", str(raw)).strip("_")
    return cleaned or "empty"


def deduplicate_columns(cols: list[str]) -> list[str]:
    seen: dict[str, int] = {}
    out: list[str] = []
    for c in cols:
        if c not in seen:
            seen[c] = 1
            out.append(c)
        else:
            seen[c] += 1
            out.append(f"{c}_{seen[c]}")
    return out


def parse_years(series: pd.Series) -> pd.Series:
    s = series.replace(
        {
            "Less than 1 year": "0",
            "More than 50 years": "51",
        }
    )
    return pd.to_numeric(s, errors="coerce")


def load_world_bank_map() -> dict[str, str]:
    """Đọc bắt buộc file CSV phân loại thu nhập World Bank FY27 (2 cột: Country, IncomeTier)."""
    if not WORLD_BANK_CSV_PATH.exists():
        raise FileNotFoundError(
            f"Không tìm thấy file World Bank tại: {WORLD_BANK_CSV_PATH}. "
            "Hãy kiểm tra lại đường dẫn WORLD_BANK_CSV_PATH."
        )

    wb_df = pd.read_csv(WORLD_BANK_CSV_PATH)
    required = {"Country", "IncomeTier"}
    if not required.issubset(wb_df.columns):
        raise ValueError(
            f"File {WORLD_BANK_CSV_PATH} thiếu cột bắt buộc {required}. "
            f"Các cột hiện có: {list(wb_df.columns)}"
        )

    mapping: dict[str, str] = {}
    for _, row in wb_df.dropna(subset=["Country", "IncomeTier"]).iterrows():
        country = str(row["Country"]).strip()
        tier = str(row["IncomeTier"]).strip()
        mapping[country] = tier

    mapping.setdefault("Taiwan", "HighIncome")
    print(f"[World Bank] Đã nạp {len(mapping)} quốc gia từ {WORLD_BANK_CSV_PATH}")
    return mapping


def split_tokens(cell: object) -> list[str]:
    if pd.isna(cell):
        return []
    text = str(cell).strip()
    if not text:
        return []
    return [tok.strip() for tok in text.split(";") if tok.strip()]


def lang_to_col_name(lang: str) -> str:
    return "Lang_" + lang.split(" (")[0].replace("/", "_").replace(
        "#", "Sharp"
    ).replace("+", "p").replace(" ", "_")


def _interpret_cramers_v(v: float | None) -> str:
    if v is None:
        return "N/A"
    if v < 0.10:
        return "rất nhỏ (negligible)"
    if v < 0.30:
        return "nhỏ (small)"
    if v < 0.50:
        return "trung bình (medium)"
    return "lớn (large)"


def _interpret_ks(stat: float | None) -> str:
    if stat is None:
        return "N/A"
    if stat < 0.10:
        return "rất nhỏ (negligible)"
    if stat < 0.20:
        return "nhỏ (small)"
    if stat < 0.35:
        return "trung bình (medium)"
    return "lớn (large)"


def _compute_chi2_block(
    r_vals: pd.Series,
    e_vals: pd.Series,
    base_vals: pd.Series,
) -> dict[str, float | int | str | bool] | None:
    """Tính Chi-square, tần số kỳ vọng, Cramér's V và chênh lệch tỷ lệ lớn nhất."""
    if len(r_vals) == 0 or len(e_vals) == 0:
        return None

    freq = base_vals.value_counts(normalize=True)
    keep_cats = set(freq[freq >= 0.01].index)
    r_grp = r_vals.where(r_vals.isin(keep_cats), "Other")
    e_grp = e_vals.where(e_vals.isin(keep_cats), "Other")

    ct = pd.DataFrame(
        {
            "retained": r_grp.value_counts(),
            "excluded": e_grp.value_counts(),
        }
    ).fillna(0)

    if ct.shape[0] < 2 or not (ct.sum(axis=0) > 0).all():
        return None

    chi2, p_val, dof, expected = chi2_contingency(ct)
    n_total = float(ct.to_numpy().sum())
    min_dim = min(ct.shape) - 1
    cramers_v = float(np.sqrt(chi2 / (n_total * min_dim))) if min_dim > 0 else 0.0

    # Kiểm tra điều kiện tần số kỳ vọng
    min_expected = float(expected.min())
    n_cells = int(expected.size)
    n_lt_1 = int((expected < 1).sum())
    n_lt_5 = int((expected < 5).sum())
    pct_lt_5 = float(n_lt_5 / n_cells) if n_cells > 0 else 0.0
    assumption_ok = (n_lt_1 == 0) and (pct_lt_5 <= 0.20)

    # Chênh lệch tỷ lệ lớn nhất giữa tập giữ lại và tập bị loại
    r_prop = ct["retained"] / ct["retained"].sum()
    e_prop = ct["excluded"] / ct["excluded"].sum()
    abs_diff = (r_prop - e_prop).abs()
    max_diff_cat = str(abs_diff.idxmax())
    max_diff = float(abs_diff.max())

    return {
        "n_retained": int(ct["retained"].sum()),
        "n_excluded": int(ct["excluded"].sum()),
        "chi2": float(chi2),
        "p_value": float(p_val),
        "dof": int(dof),
        "cramers_v": cramers_v,
        "v_level": _interpret_cramers_v(cramers_v),
        "min_expected": min_expected,
        "cells_lt_1": n_lt_1,
        "cells_lt_5": n_lt_5,
        "pct_cells_lt_5": pct_lt_5,
        "chi2_assumption_ok": assumption_ok,
        "max_prop_diff": max_diff,
        "max_prop_diff_category": max_diff_cat,
        "retained_prop_at_max": float(r_prop.loc[max_diff_cat]),
        "excluded_prop_at_max": float(e_prop.loc[max_diff_cat]),
    }


def run_representativeness_check(
    df_base: pd.DataFrame,
    retained_index: pd.Index,
) -> dict[str, dict[str, object]]:
    """
    Kiểm định tính đại diện giữa tập GIỮ LẠI và tập BỊ LOẠI
    so với tập nền đã lọc đúng đối tượng mục tiêu và lương hợp lệ (sau bước 7).
    Kết luận dựa vào độ lớn hiệu ứng (Cramér's V, KS stat, max_prop_diff), không dựa vào p-value.
    """
    retained = df_base.loc[retained_index]
    excluded = df_base.drop(index=retained_index)
    report: dict[str, dict[str, object]] = {}

    print("\n=== KIỂM ĐỊNH TÍNH ĐẠI DIỆN (TẬP GIỮ LẠI vs TẬP BỊ LOẠI) ===")
    print(
        f"Tập nền (đúng đối tượng, chưa lọc lương): {len(df_base):,} | "
        f"Giữ lại: {len(retained):,} ({len(retained) / len(df_base):.1%}) | "
        f"Bị loại: {len(excluded):,} ({len(excluded) / len(df_base):.1%})"
    )

    if len(excluded) == 0:
        print("Không có dòng nào bị loại ở bước 8-9, bỏ qua kiểm định.")
        return report

    # 1. Biến phân loại: Chi-square + tần số kỳ vọng + V (có & bỏ Missing) + max_prop_diff
    cat_cols = [
        c
        for c in ["Country", "Age", "EdLevel", "DevType", "OrgSize"]
        if c in df_base.columns
    ]
    for col in cat_cols:
        with_missing = _compute_chi2_block(
            retained[col].fillna("Missing").astype(str),
            excluded[col].fillna("Missing").astype(str),
            df_base[col].fillna("Missing").astype(str),
        )
        no_missing = _compute_chi2_block(
            retained[col].dropna().astype(str),
            excluded[col].dropna().astype(str),
            df_base[col].dropna().astype(str),
        )

        report[col] = {
            "test": "chi2",
            "with_missing": with_missing,
            "without_missing": no_missing,
        }

        if with_missing is not None:
            ok_tag = "OK" if with_missing["chi2_assumption_ok"] else "WARN"
            print(
                f"- {col:<10} [có Missing] | "
                f"V={with_missing['cramers_v']:.3f} ({with_missing['v_level']}) | "
                f"maxΔp={with_missing['max_prop_diff']:.1%} ({with_missing['max_prop_diff_category']}) | "
                f"minE={with_missing['min_expected']:.1f}, <5: {with_missing['pct_cells_lt_5']:.1%} [{ok_tag}] | "
                f"p={with_missing['p_value']:.3e}"
            )
        if no_missing is not None:
            ok_tag = "OK" if no_missing["chi2_assumption_ok"] else "WARN"
            print(
                f"  {'':<10} [bỏ Missing] | "
                f"V={no_missing['cramers_v']:.3f} ({no_missing['v_level']}) | "
                f"maxΔp={no_missing['max_prop_diff']:.1%} ({no_missing['max_prop_diff_category']}) | "
                f"minE={no_missing['min_expected']:.1f}, <5: {no_missing['pct_cells_lt_5']:.1%} [{ok_tag}] | "
                f"p={no_missing['p_value']:.3e}"
            )

    # 2. Biến số: KS test
    for col in [c for c in ["YearsCode", "WorkExp"] if c in df_base.columns]:
        r_num = parse_years(retained[col]).dropna()
        e_num = parse_years(excluded[col]).dropna()
        if len(r_num) > 0 and len(e_num) > 0:
            stat, p_val = ks_2samp(r_num, e_num)
            ks_val = float(stat)
            ks_level = _interpret_ks(ks_val)
            report[col] = {
                "test": "ks_2samp",
                "statistic": ks_val,
                "ks_level": ks_level,
                "p_value": float(p_val),
                "n_retained": len(r_num),
                "n_excluded": len(e_num),
                "retained_median": float(r_num.median()),
                "excluded_median": float(e_num.median()),
            }
            print(
                f"- {col:<10} [KS]         | "
                f"KS={ks_val:.3f} ({ks_level}) | "
                f"Median giữ={r_num.median():.1f}, loại={e_num.median():.1f} | "
                f"n_loại={len(e_num):,} | p={p_val:.3e}"
            )

    print(
        "Kết luận: Đánh giá tính đại diện dựa vào độ lớn hiệu ứng (Cramér's V, KS stat, maxΔp),\n"
        "KHÔNG dựa vào p-value (vì N lớn nên p gần như luôn rất nhỏ dù chênh lệch thực tế không đáng kể).\n"
        "Nếu cột nào ghi [WARN], cần lưu ý điều kiện tần số kỳ vọng Chi-square chưa đạt (minE < 1 hoặc >20% ô < 5)."
    )
    return report


def add_grouped_multihot(
    df: pd.DataFrame,
    col: str,
    groups: dict[str, set[str]],
    log_unmapped: bool = True,
) -> pd.DataFrame:
    """Tạo các cột cờ nhị phân 0/1 theo nhóm công nghệ (đã bỏ *_count)."""
    token_lists = df[col].apply(split_tokens)
    out = pd.DataFrame(index=df.index)

    known_tokens: set[str] = set()
    for g_name, g_tokens in groups.items():
        known_tokens |= g_tokens
        out[g_name] = token_lists.apply(
            lambda toks, gt=g_tokens: int(any(t in gt for t in toks))
        )

    if log_unmapped:
        unmapped_counts: dict[str, int] = {}
        for toks in token_lists:
            for t in set(toks):
                if t not in known_tokens:
                    unmapped_counts[t] = unmapped_counts.get(t, 0) + 1
        if unmapped_counts:
            top_unmapped = sorted(unmapped_counts.items(), key=lambda kv: -kv[1])[:8]
            print(
                f"  [Info] {col}: có {len(unmapped_counts)} token chưa nằm trong group (top: {top_unmapped})"
            )

    return out


def encode_languages_fit_transform(
    train_series: pd.Series,
    test_series: pd.Series,
    min_freq: float,
) -> tuple[pd.DataFrame, pd.DataFrame, list[str], dict[str, str]]:
    """Chỉ học danh sách ngôn ngữ giữ lại (>= min_freq) trên tập Train (đã bỏ Lang_count)."""
    train_tokens = train_series.apply(lambda x: set(split_tokens(x)))
    test_tokens = test_series.apply(lambda x: set(split_tokens(x)))

    doc_freq: dict[str, int] = {}
    for toks in train_tokens:
        for t in toks:
            doc_freq[t] = doc_freq.get(t, 0) + 1

    n_train = len(train_series)
    kept_langs = sorted(
        [lang for lang, cnt in doc_freq.items() if (cnt / n_train) >= min_freq]
    )
    kept_set = set(kept_langs)
    rename_map = {lang: lang_to_col_name(lang) for lang in kept_langs}

    def build_frame(token_sets: pd.Series) -> pd.DataFrame:
        data: dict[str, pd.Series] = {}
        for lang in kept_langs:
            col_name = rename_map[lang]
            data[col_name] = token_sets.apply(lambda ts, lg=lang: int(lg in ts))
        data["Lang_Other"] = token_sets.apply(
            lambda ts: int(any(t not in kept_set for t in ts))
        )
        return pd.DataFrame(data, index=token_sets.index)

    return build_frame(train_tokens), build_frame(test_tokens), kept_langs, rename_map


def assign_global_salary_labels(
    y_train_raw: pd.Series,
    y_test_raw: pd.Series,
) -> tuple[pd.Series, pd.Series, list[float]]:
    """
    Tính ngưỡng phân vị (1/3, 2/3) CHUNG TOÀN THẾ GIỚI chỉ trên tập Train,
    không cắt hay trim cận trên. Áp cặp ngưỡng đó sang cả Train và Test.
    """
    q33, q67 = (float(x) for x in y_train_raw.quantile([1 / 3, 2 / 3]))

    def map_labels(salary_series: pd.Series) -> pd.Series:
        labels = np.where(
            salary_series <= q33,
            0,  # Low
            np.where(salary_series <= q67, 1, 2),  # Mid / High
        )
        return pd.Series(
            labels, index=salary_series.index, name="Salary_Class", dtype=int
        )

    return map_labels(y_train_raw), map_labels(y_test_raw), [q33, q67]


def fit_export_pca_lda(
    X_train_scaled: pd.DataFrame,
    X_test_scaled: pd.DataFrame,
    y_train: pd.Series,
    output_dir: Path,
    tr_tag: int,
    te_tag: int,
) -> dict[str, object]:
    """Fit PCA & LDA chỉ trên Train đã scale rồi xuất file CSV."""
    pca = PCA(n_components=PCA_VARIANCE_RATIO, random_state=RANDOM_STATE)
    Z_tr_pca = pca.fit_transform(X_train_scaled)
    Z_te_pca = pca.transform(X_test_scaled)
    pca_cols = [f"PC{i + 1}" for i in range(Z_tr_pca.shape[1])]
    pd.DataFrame(Z_tr_pca, columns=pca_cols).to_csv(
        output_dir / f"X_train_{tr_tag}_pca.csv", index=False
    )
    pd.DataFrame(Z_te_pca, columns=pca_cols).to_csv(
        output_dir / f"X_test_{te_tag}_pca.csv", index=False
    )

    lda = LinearDiscriminantAnalysis(n_components=LDA_N_COMPONENTS)
    Z_tr_lda = lda.fit_transform(X_train_scaled, y_train)
    Z_te_lda = lda.transform(X_test_scaled)
    lda_cols = [f"LD{i + 1}" for i in range(Z_tr_lda.shape[1])]
    pd.DataFrame(Z_tr_lda, columns=lda_cols).to_csv(
        output_dir / f"X_train_{tr_tag}_lda.csv", index=False
    )
    pd.DataFrame(Z_te_lda, columns=lda_cols).to_csv(
        output_dir / f"X_test_{te_tag}_lda.csv", index=False
    )

    print(
        f"[C.8] PCA: {Z_tr_pca.shape[1]} chiều "
        f"(giữ {pca.explained_variance_ratio_.sum():.2%} phương sai) "
        f"| LDA: {Z_tr_lda.shape[1]} chiều "
        f"(EVR: {np.round(lda.explained_variance_ratio_, 4).tolist()})"
    )
    return {
        "pca_variance_ratio_target": PCA_VARIANCE_RATIO,
        "pca_n_components": int(Z_tr_pca.shape[1]),
        "pca_explained_variance_sum": float(pca.explained_variance_ratio_.sum()),
        "lda_n_components": int(Z_tr_lda.shape[1]),
        "lda_explained_variance_ratio": [
            float(v) for v in lda.explained_variance_ratio_
        ],
    }


# ==============================================================================
# PIPELINE CHÍNH
# ==============================================================================
def main() -> None:
    if not RAW_INPUT_PATH.exists():
        raise FileNotFoundError(
            f"Không tìm thấy dữ liệu gốc tại {RAW_INPUT_PATH}. "
            "Hãy cập nhật RAW_INPUT_PATH đúng với đường dẫn file CSV của nhóm."
        )

    df_raw = pd.read_csv(RAW_INPUT_PATH, low_memory=False)
    print(f"Đã nạp dữ liệu gốc: {df_raw.shape}")

    wb_map = load_world_bank_map()

    # ==========================================================================
    # GIAI ĐOẠN A: LỌC QUY TẮC CỐ ĐỊNH (STATELESS — TRƯỚC KHI CHIA TRAIN/TEST)
    # ==========================================================================
    required_cols = (
        BASE_FEATURE_COLS + MULTI_SELECT_COLS + FILTER_ONLY_COLS + [TARGET_RAW_COL]
    )
    missing_cols = [c for c in required_cols if c not in df_raw.columns]
    if missing_cols:
        raise KeyError(
            f"Thiếu các cột bắt buộc trong dữ liệu gốc: {missing_cols}. "
            "Kiểm tra lại tên cột so với phiên bản khảo sát Stack Overflow đang dùng."
        )

    df = df_raw[required_cols].copy()
    funnel: dict[str, int] = {"0_raw": len(df)}

    df = df[df["MainBranch"] == "I am a developer by profession"]
    funnel["1_developer_by_profession"] = len(df)

    emp_str = df["Employment"].fillna("").astype(str)
    df = df[
        emp_str.str.contains("Employed", na=False)
        & ~emp_str.str.contains("Student", na=False)
    ]
    funnel["2_employed_non_student"] = len(df)

    df[TARGET_RAW_COL] = pd.to_numeric(df[TARGET_RAW_COL], errors="coerce")
    df = df[df[TARGET_RAW_COL].notna()]
    funnel["3_has_salary"] = len(df)

    df = df[df["OrgSize"] != "Just me - I am a freelancer, sole proprietor, etc."]
    funnel["4_drop_orgsize_freelancer"] = len(df)

    df = df[~df["DevType"].isin(DEVTYPE_DROP_VALUES)]
    funnel["5_drop_non_dev_devtype"] = len(df)

    df = df.drop(columns=FILTER_ONLY_COLS)

    df["Age"] = df["Age"].replace(AGE_REPLACE)
    df = df[df["Age"].notna() & (df["Age"] != "Prefer not to say")]
    funnel["6_valid_age"] = len(df)

    df = df[
        (df[TARGET_RAW_COL] >= SALARY_MIN_USD) & (df[TARGET_RAW_COL] <= SALARY_MAX_USD)
    ]
    funnel["7_salary_range_filter"] = len(df)

    df["YearsCode"] = parse_years(df["YearsCode"])
    df["WorkExp"] = parse_years(df["WorkExp"])

    mask_18_24_missing = (df["Age"] == "18-24 years old") & df["WorkExp"].isna()
    df.loc[mask_18_24_missing, "WorkExp"] = 0.0
    if DROP_MISSING_WORKEXP:
        df = df[df["WorkExp"].notna()]
    funnel["8_after_workexp_nan"] = len(df)

    # ĐÃ BỎ ràng buộc WorkExp <= YearsCode để giữ trường hợp chuyển ngành
    max_yc = df["Age"].map(AGE_MAX_YEARS_CODE)
    max_we = df["Age"].map(AGE_MAX_WORK_EXP)
    valid_yc = df["YearsCode"].isna() | (
        (df["YearsCode"] >= 0) & (df["YearsCode"] <= max_yc)
    )
    valid_we = df["WorkExp"].isna() | ((df["WorkExp"] >= 0) & (df["WorkExp"] <= max_we))
    df = df[valid_yc & valid_we]
    funnel["9_valid_exp_logic"] = len(df)

    df["ToolCountWork"] = pd.to_numeric(df["ToolCountWork"], errors="coerce").clip(
        lower=0, upper=TOOL_COUNT_CLIP_MAX
    )

    for col in MULTI_SELECT_COLS:
        df[col] = df[col].fillna("").astype(str)

    df["Country"] = (
        df["Country"].fillna("Unknown").astype(str).str.strip().replace(COUNTRY_REPLACE)
    )
    df["Age_num"] = df["Age"].map(AGE_MAP)
    df["OrgSize"] = (
        df["OrgSize"]
        .replace({"I don't know": np.nan, "I don’t know": np.nan})
        .map(ORG_MAP)
    )
    df["ICorPM"] = df["ICorPM"].map(ICORPM_MAP)
    df["PurchaseInfluence"] = (
        df["PurchaseInfluence"].map(PURCHASE_LABEL_MAP).fillna("Unknown")
    )
    df["RemoteWork"] = df["RemoteWork"].map(REMOTE_MAP).fillna("Unknown")
    df["EdLevel"] = (
        df["EdLevel"]
        .astype("string")
        .str.replace("’", "'", regex=False)
        .fillna("Unknown")
        .astype(str)
        .str.strip()
    )
    df["DevType"] = df["DevType"].map(DEV_MAP).fillna("Other")
    df["Industry"] = df["Industry"].map(INDUSTRY_MAP).fillna("Other")
    df["AISelect"] = df["AISelect"].map(AI_SELECT_MAP).fillna("Unknown")

    emp = df_raw["Employment"].fillna("").astype(str)
    base = df_raw[
        (df_raw["MainBranch"] == "I am a developer by profession")
        & emp.str.contains("Employed")
        & ~emp.str.contains("Student")
        & (df_raw["OrgSize"] != "Just me - I am a freelancer, sole proprietor, etc.")
        & ~df_raw["DevType"].isin(DEVTYPE_DROP_VALUES)
    ]

    rep_report = run_representativeness_check(base, df.index)

    print("\n=== PHỄU LỌC DỮ LIỆU (GIAI ĐOẠN A) ===")
    for step_name, count in funnel.items():
        print(f"- {step_name:<28}: {count:,}")

    # ==========================================================================
    # GIAI ĐOẠN B: CHIA TẬP TRAIN / TEST (CHỐNG DATA LEAKAGE)
    # ==========================================================================
    wb_tier_strat = df["Country"].map(wb_map).fillna("Unknown_Tier")
    tier_counts = wb_tier_strat.value_counts()
    strat_col = wb_tier_strat.where(wb_tier_strat.map(tier_counts) >= 2, "Rare_Tier")
    if (strat_col.value_counts() < 2).any():
        strat_col = None

    X = df.drop(columns=[TARGET_RAW_COL, "Age"])
    X["Age"] = df["Age_num"]
    X = X.drop(columns=["Age_num"])
    y_raw = df[TARGET_RAW_COL]

    X_train, X_test, y_train_raw, y_test_raw = train_test_split(
        X,
        y_raw,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
        stratify=strat_col,
    )
    X_train = X_train.copy()
    X_test = X_test.copy()

    print(
        f"\n[Giai đoạn B] Đã chia Train/Test ({SPLIT_TAG}): Train={len(X_train):,}, Test={len(X_test):,}"
    )

    # ==========================================================================
    # GIAI ĐOẠN C: HỌC THAM SỐ CHỈ TRÊN TRAIN (.fit -> .transform)
    # ==========================================================================

    # C.1. Gom nhóm Country >= 0.8% trên Train; còn lại tách 2 nhóm: Other_HighIncome vs Other
    train_country_freq = X_train["Country"].value_counts(normalize=True)
    keep_countries = sorted(
        train_country_freq[train_country_freq >= COUNTRY_MIN_FREQ].index.tolist()
    )
    keep_countries_set = set(keep_countries)
    n_min_equiv = int(np.ceil(COUNTRY_MIN_FREQ * len(X_train)))

    def map_to_country_group(country: str) -> str:
        if country in keep_countries_set:
            return country
        if wb_map.get(country) == "HighIncome":
            return "Other_HighIncome"
        return "Other"

    unlisted_countries = sorted(
        (set(X_train["Country"]) | set(X_test["Country"]))
        - keep_countries_set
        - set(wb_map.keys())
    )
    if unlisted_countries:
        print(
            f"  [Info] Quốc gia < {COUNTRY_MIN_FREQ:.1%} chưa khớp tên trong "
            f"{WORLD_BANK_CSV_PATH.name} (gom vào Other): {unlisted_countries[:15]}"
        )

    X_train["Country_Group"] = X_train["Country"].apply(map_to_country_group)
    X_test["Country_Group"] = X_test["Country"].apply(map_to_country_group)
    X_train = X_train.drop(columns=["Country"])
    X_test = X_test.drop(columns=["Country"])
    print(
        f"[C.1] Ngưỡng Country >= {COUNTRY_MIN_FREQ:.1%} (~{n_min_equiv} mẫu Train): "
        f"giữ riêng {len(keep_countries)} quốc gia (+ Other_HighIncome, Other = "
        f"{X_train['Country_Group'].nunique()} nhóm)."
    )

    # C.2. Tạo nhãn Salary_Class CHUNG TOÀN THẾ GIỚI (CHỈ học ngưỡng q33/q67 trên y_train_raw)
    y_train, y_test, global_salary_thr = assign_global_salary_labels(
        y_train_raw, y_test_raw
    )
    print(
        f"[C.2] Ngưỡng lương toàn cầu Train (USD): q33={global_salary_thr[0]:,.2f}, "
        f"q67={global_salary_thr[1]:,.2f}"
    )
    print(
        f"      Phân bố nhãn y_train: {y_train.value_counts().sort_index().to_dict()}"
    )
    print(f"      Phân bố nhãn y_test : {y_test.value_counts().sort_index().to_dict()}")

    # C.3. Điền giá trị khuyết (Median / Mode) CHỈ tính trên X_train
    age_yc_med = X_train.groupby("Age")["YearsCode"].median()
    global_yc_med = float(X_train["YearsCode"].median())
    X_train["YearsCode"] = (
        X_train["YearsCode"]
        .fillna(X_train["Age"].map(age_yc_med))
        .fillna(global_yc_med)
    )
    X_test["YearsCode"] = (
        X_test["YearsCode"].fillna(X_test["Age"].map(age_yc_med)).fillna(global_yc_med)
    )

    median_cols = ["WorkExp", "OrgSize", "ToolCountWork"]
    fitted_medians: dict[str, float] = {}
    for col in median_cols:
        med_val = float(X_train[col].median())
        fitted_medians[col] = med_val
        X_train[col] = X_train[col].fillna(med_val)
        X_test[col] = X_test[col].fillna(med_val)

    mode_cols = ["ICorPM"]
    fitted_modes: dict[str, object] = {}
    for col in mode_cols:
        mode_val = X_train[col].mode().iloc[0]
        fitted_modes[col] = (
            mode_val.item() if isinstance(mode_val, np.generic) else mode_val
        )
        X_train[col] = X_train[col].fillna(mode_val)
        X_test[col] = X_test[col].fillna(mode_val)

    # C.4. Multi-hot cho ngôn ngữ & 7 cột công nghệ (ĐÃ BỎ *_count)
    print("[C.4] Mã hóa Multi-hot cho các cột công nghệ:")
    lang_tr_df, lang_te_df, kept_langs, lang_rename_map = (
        encode_languages_fit_transform(
            X_train["LanguageHaveWorkedWith"],
            X_test["LanguageHaveWorkedWith"],
            min_freq=LANG_MIN_FREQ,
        )
    )
    print(
        f"  - LanguageHaveWorkedWith: giữ {len(kept_langs)} ngôn ngữ >= {LANG_MIN_FREQ:.0%} Train (+ Lang_Other)"
    )

    tech_configs = [
        ("DatabaseHaveWorkedWith", DB_GROUPS),
        ("PlatformHaveWorkedWith", PLAT_GROUPS),
        ("WebframeHaveWorkedWith", WEB_GROUPS),
        ("DevEnvsHaveWorkedWith", IDE_GROUPS),
        ("OfficeStackAsyncHaveWorkedWith", OFFICE_GROUPS),
        ("OpSysProfessional use", OS_GROUPS),
        ("AIModelsHaveWorkedWith", AI_GROUPS),
    ]

    extra_tr_parts = [lang_tr_df]
    extra_te_parts = [lang_te_df]
    for col, grp_dict in tech_configs:
        extra_tr_parts.append(
            add_grouped_multihot(X_train, col, grp_dict, log_unmapped=True)
        )
        extra_te_parts.append(
            add_grouped_multihot(X_test, col, grp_dict, log_unmapped=False)
        )

    X_train = pd.concat(
        [X_train.drop(columns=MULTI_SELECT_COLS)] + extra_tr_parts, axis=1
    )
    X_test = pd.concat(
        [X_test.drop(columns=MULTI_SELECT_COLS)] + extra_te_parts, axis=1
    )

    # C.5. One-Hot Encoding (EdLevel và PurchaseInfluence đều One-Hot)
    onehot_cols = [
        "EdLevel",
        "PurchaseInfluence",
        "DevType",
        "Country_Group",
        "Industry",
        "RemoteWork",
        "AISelect",
    ]
    X_train = pd.get_dummies(X_train, columns=onehot_cols, dtype=int)
    X_test = pd.get_dummies(X_test, columns=onehot_cols, dtype=int)
    X_test = X_test.reindex(columns=X_train.columns, fill_value=0)

    clean_cols = deduplicate_columns([sanitize_name(c) for c in X_train.columns])
    X_train.columns = clean_cols
    X_test.columns = clean_cols

    assert X_train.isna().sum().sum() == 0, "X_train vẫn còn NaN!"
    assert X_test.isna().sum().sum() == 0, "X_test vẫn còn NaN!"
    assert list(X_train.columns) == list(X_test.columns), "Lệch cột Train / Test!"
    assert X_train.select_dtypes(exclude="number").shape[1] == 0, (
        "Vẫn còn cột không phải dạng số!"
    )

    # C.6. Tách danh sách cột số liên tục/thứ bậc vs cột nhị phân 0/1
    numeric_to_scale = [
        c
        for c in ["Age", "YearsCode", "WorkExp", "OrgSize", "ToolCountWork"]
        if c in X_train.columns
    ]
    binary_cols = [c for c in X_train.columns if c not in numeric_to_scale]

    non_binary_left = [
        c for c in binary_cols if not set(X_train[c].unique()).issubset({0, 1})
    ]
    assert not non_binary_left, (
        f"Có cột không phải nhị phân bị bỏ sót khỏi StandardScaler: {non_binary_left}"
    )

    # C.7. Chuẩn hóa có chọn lọc (CHỈ scale biến số liên tục/thứ bậc, giữ nguyên 0/1)
    ct = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), numeric_to_scale),
            ("bin", "passthrough", binary_cols),
        ],
        remainder="drop",
    )
    ordered_cols = numeric_to_scale + binary_cols
    X_train_scaled = pd.DataFrame(
        ct.fit_transform(X_train), columns=ordered_cols, index=X_train.index
    )
    X_test_scaled = pd.DataFrame(
        ct.transform(X_test), columns=ordered_cols, index=X_test.index
    )

    # ==========================================================================
    # LƯU KẾT QUẢ & ARTIFACTS
    # ==========================================================================
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    tr_tag = int(round((1 - TEST_SIZE) * 100))
    te_tag = int(round(TEST_SIZE * 100))

    X_train[ordered_cols].to_csv(OUTPUT_DIR / f"X_train_{tr_tag}.csv", index=False)
    X_test[ordered_cols].to_csv(OUTPUT_DIR / f"X_test_{te_tag}.csv", index=False)
    X_train_scaled.to_csv(OUTPUT_DIR / f"X_train_{tr_tag}_scaled.csv", index=False)
    X_test_scaled.to_csv(OUTPUT_DIR / f"X_test_{te_tag}_scaled.csv", index=False)

    # Lưu thêm nhãn lương liên tục gốc (USD) để chạy Hồi quy
    y_train_raw.to_csv(
        OUTPUT_DIR / f"y_train_{tr_tag}_regression.csv",
        index=False,
        header=["ConvertedCompYearly"],
    )
    y_test_raw.to_csv(
        OUTPUT_DIR / f"y_test_{te_tag}_regression.csv",
        index=False,
        header=["ConvertedCompYearly"],
    )

    dim_meta: dict[str, object] = {}
    if ENABLE_PCA_LDA:
        dim_meta = fit_export_pca_lda(
            X_train_scaled,
            X_test_scaled,
            y_train,
            OUTPUT_DIR,
            tr_tag,
            te_tag,
        )

    artifacts = {
        "split": {
            "test_size": TEST_SIZE,
            "split_tag": SPLIT_TAG,
            "random_state": RANDOM_STATE,
        },
        "world_bank_source": str(WORLD_BANK_CSV_PATH),
        "salary_filter": {"min_usd": SALARY_MIN_USD, "max_usd": SALARY_MAX_USD},
        "salary_label_strategy": "global_tertiles_on_train",
        "global_salary_thresholds_train_usd": global_salary_thr,
        "workexp_vs_yearscode_constraint": False,
        "funnel_counts": funnel,
        "representativeness_retained_vs_excluded": rep_report,
        "country_grouping": {
            "strategy": "freq_on_train_plus_2_world_bank_other_groups",
            "min_freq_train": COUNTRY_MIN_FREQ,
            "min_count_equivalent": n_min_equiv,
            "kept_countries": keep_countries,
            "other_groups": ["Other_HighIncome", "Other"],
            "unlisted_countries_to_other": unlisted_countries,
            "train_group_counts": {
                k: int(v)
                for k, v in X_train.filter(like="Country_Group_").sum().items()
            },
        },
        "imputation": {
            "years_code_median_by_age": {
                str(k): float(v) for k, v in age_yc_med.items()
            },
            "years_code_global_median": global_yc_med,
            "fitted_medians": fitted_medians,
            "fitted_modes": fitted_modes,
        },
        "language_encoding": {
            "min_freq_train": LANG_MIN_FREQ,
            "kept_languages": kept_langs,
            "rename_map": lang_rename_map,
        },
        "feature_schema": {
            "numeric_scaled_columns": numeric_to_scale,
            "binary_unscaled_columns": binary_cols,
            "final_columns": ordered_cols,
        },
        "dim_reduction": dim_meta,
    }
    (OUTPUT_DIR / "pipeline_artifacts.json").write_text(
        json.dumps(artifacts, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    print(f"\nHOÀN TẤT! Kết quả lưu tại: {OUTPUT_DIR}")
    print(
        f"- Features      : X_train={X_train_scaled.shape}, X_test={X_test_scaled.shape}"
    )
    print(f"- Artifacts JSON: {OUTPUT_DIR / 'pipeline_artifacts.json'}")


if __name__ == "__main__":
    main()
