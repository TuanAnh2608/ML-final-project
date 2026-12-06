"""
Bước 5: Giảm chiều giá trị, gom nhóm đặc trưng và mã hóa các cột độc lập.
- Giữ nguyên cột RemoteWork (còn NaN) và ConvertedCompYearly (dạng số) để xử lý sau khi chia Train/Test ở bước 6.
- Xuất kèm file cấu hình encoding_config.json để đồng bộ schema cho toàn nhóm.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

# ==============================================================================
# CẤU HÌNH ĐƯỜNG DẪN
# ==============================================================================
INPUT_PATH = Path("./src/datasets/filtered_data.csv")
OUTPUT_DATA_PATH = Path("./src/datasets/processed_data.csv")
OUTPUT_CONFIG_PATH = Path("./src/datasets/encoding_config.json")


def add_grouped_multihot(
    df: pd.DataFrame,
    source_col: str,
    count_col: str,
    groups: dict[str, set[str]],
) -> pd.DataFrame:
    """Tạo cột đếm số lượng và các cột nhị phân (0/1) theo từ điển gom nhóm."""
    dummies = df[source_col].fillna("").str.get_dummies(sep=";")
    df[count_col] = dummies.sum(axis=1)

    for group_name, members in groups.items():
        cols = [c for c in members if c in dummies.columns]
        if cols:
            df[group_name] = (dummies[cols].sum(axis=1) > 0).astype(int)
        else:
            df[group_name] = 0

    return df.drop(columns=[source_col])


def main() -> None:
    df = pd.read_csv(INPUT_PATH, low_memory=False)
    print(f"Dữ liệu đầu vào: {df.shape}")

    # ==========================================================================
    # 1. XÓA CỘT NHIỄU & LỌC DÒNG KHÔNG PHÙ HỢP
    # ==========================================================================
    drop_cols = ["OpSysPersonal use", "AIAgents"]
    df.drop(columns=[c for c in drop_cols if c in df.columns], inplace=True)

    df = df[df["DevType"] != "Student"].copy()
    df = df[
        df["OrgSize"] != "Just me - I am a freelancer, sole proprietor, etc."
    ].copy()

    # ==========================================================================
    # 2. ÁNH XẠ CÁC CỘT THỨ BẬC (ORDINAL) & NHỊ PHÂN / PHÂN LOẠI ĐƠN
    # ==========================================================================
    # --- Age ---
    age_replace = {
        "55-64 years old": "55 years or older",
        "65 years or older": "55 years or older",
    }
    age_map = {
        "18-24 years old": 0,
        "25-34 years old": 1,
        "35-44 years old": 2,
        "45-54 years old": 3,
        "55 years or older": 4,
    }
    df["Age"] = df["Age"].replace(age_replace).map(age_map)

    # --- EdLevel (chuẩn hóa dấu nháy cong -> thẳng trước khi map; 'Other' -> NaN) ---
    ed_map = {
        "Primary/elementary school": 0,
        "Secondary school (e.g. American high school, German Realschule or Gymnasium, etc.)": 0,
        "Some college/university study without earning a degree": 1,
        "Associate degree (A.A., A.S., etc.)": 1,
        "Bachelor's degree (B.A., B.S., B.Eng., etc.)": 2,
        "Master's degree (M.A., M.S., M.Eng., MBA, etc.)": 3,
        "Professional degree (JD, MD, Ph.D, Ed.D, etc.)": 4,
        # "Other (please specify):" / "Something else" -> NaN, điền Median ở bước 6
    }
    df["EdLevel"] = (
        df["EdLevel"].astype("string").str.replace("’", "'", regex=False).map(ed_map)
    )

    # --- DevType ---
    dev_map = {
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
    df["DevType"] = df["DevType"].map(dev_map).fillna("Other")

    # --- OrgSize ("I don’t know" -> NaN, điền Median ở bước 6) ---
    org_map = {
        "Less than 20 employees": 0,
        "20 to 99 employees": 1,
        "100 to 499 employees": 2,
        "500 to 999 employees": 3,
        "1,000 to 4,999 employees": 4,
        "5,000 to 9,999 employees": 5,
        "10,000 or more employees": 6,
    }
    df["OrgSize"] = df["OrgSize"].map(org_map)

    # --- ICorPM (NaN điền Mode ở bước 6) ---
    icorpm_map = {
        "Individual contributor": 0,
        "People manager": 1,
    }
    df["ICorPM"] = df["ICorPM"].map(icorpm_map)

    # --- RemoteWork (Giữ nguyên dạng chữ + NaN để điền Mode & One-hot ở bước 6) ---
    remote_map = {
        "Remote": "Remote",
        "Hybrid (some remote, leans heavy to in-person)": "Hybrid_InPerson",
        "Hybrid (some in-person, leans heavy to flexibility)": "Hybrid_Flexible",
        "In-person": "InPerson",
        "Your choice (very flexible, you can come in when you want or just as needed)": "Flexible",
    }
    df["RemoteWork"] = df["RemoteWork"].map(remote_map)

    # --- PurchaseInfluence (NaN điền Mode ở bước 6) ---
    purchase_map = {
        "No": 0,
        "Yes, I endorsed a tool that was open-source and is currently used by more than just myself but no purchase was made": 1,
        "Yes, I endorsed a tool that was ultimately not purchased or used at my organization": 1,
        "Yes, I influenced the purchase of a substantial addition to the tech stack": 2,
        "Yes, I influenced the purchase of a tool that more than five colleagues use but it is not a substantial addition to the tech stack": 2,
    }
    df["PurchaseInfluence"] = df["PurchaseInfluence"].map(purchase_map)

    # --- Country ---
    country_min_count = 100
    country_replace = {
        "Republic of Korea": "South Korea",
        "Republic of Moldova": "Moldova",
    }
    df["Country"] = df["Country"].replace(country_replace)
    vc = df["Country"].value_counts()
    keep_countries = sorted(vc[vc >= country_min_count].index.tolist())
    keep_countries_set = set(keep_countries)

    high_income_small = {
        "Japan",
        "Singapore",
        "Hong Kong (S.A.R.)",
        "Taiwan",
        "South Korea",
        "United Arab Emirates",
        "Saudi Arabia",
        "Luxembourg",
        "Iceland",
        "Isle of Man",
        "Andorra",
        "Qatar",
        "Kuwait",
        "Bahrain",
        "Oman",
    }

    def group_country(c: object) -> str:
        if pd.isna(c):
            return "Other"
        if c in keep_countries_set:
            return str(c)
        if c in high_income_small:
            return "Other_HighIncome"
        return "Other"

    df["Country"] = df["Country"].map(group_country)

    # --- Industry ---
    industry_map = {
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
    df["Industry"] = df["Industry"].map(industry_map).fillna("Other")

    # --- AISelect ("Unknown" -> NaN, điền Median ở bước 6) ---
    ai_select_map = {
        "No, and I don't plan to": 0,
        "No, but I plan to soon": 0,
        "Yes, I use AI tools monthly or infrequently": 1,
        "Yes, I use AI tools weekly": 2,
        "Yes, I use AI tools daily": 3,
    }
    df["AISelect"] = df["AISelect"].map(ai_select_map)

    # ==========================================================================
    # 3. XỬ LÝ CÁC CỘT CHỌN NHIỀU (MULTI-SELECT)
    # ==========================================================================
    # --- LanguageHaveWorkedWith (ngưỡng tần suất >= 0.03 + Lang_Other) ---
    lang_freq_threshold = 0.03
    lang = df["LanguageHaveWorkedWith"].fillna("").str.get_dummies(sep=";")
    freq = lang.mean().sort_values(ascending=False)
    keep_langs = freq[freq >= lang_freq_threshold].index.tolist()
    rare_langs = freq[freq < lang_freq_threshold].index.tolist()

    df["Lang_count"] = lang.sum(axis=1)
    lang_top = lang[keep_langs].copy()
    lang_rename_map = {
        c: (
            "Lang_"
            + c.split(" (")[0]
            .replace("/", "_")
            .replace("#", "Sharp")
            .replace("+", "p")
            .replace(" ", "_")
        )
        for c in keep_langs
    }
    lang_top.columns = [lang_rename_map[c] for c in keep_langs]
    lang_top["Lang_Other"] = (
        (lang[rare_langs].sum(axis=1) > 0).astype(int) if rare_langs else 0
    )
    df = pd.concat([df.drop(columns=["LanguageHaveWorkedWith"]), lang_top], axis=1)

    # --- DatabaseHaveWorkedWith (thay bằng db_groups gốc của bạn nếu khác) ---
    db_groups = {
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
    df = add_grouped_multihot(df, "DatabaseHaveWorkedWith", "DB_count", db_groups)

    # --- PlatformHaveWorkedWith (thay bằng plat_groups gốc của bạn nếu khác) ---
    plat_groups = {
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
    df = add_grouped_multihot(df, "PlatformHaveWorkedWith", "Plat_count", plat_groups)

    # --- WebframeHaveWorkedWith (thay bằng web_groups gốc của bạn nếu khác) ---
    web_groups = {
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
    df = add_grouped_multihot(df, "WebframeHaveWorkedWith", "Web_count", web_groups)

    # --- DevEnvsHaveWorkedWith ---
    ide_groups = {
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
    df = add_grouped_multihot(df, "DevEnvsHaveWorkedWith", "IDE_count", ide_groups)

    # --- OfficeStackAsyncHaveWorkedWith ---
    office_groups = {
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
    df = add_grouped_multihot(
        df, "OfficeStackAsyncHaveWorkedWith", "Office_count", office_groups
    )

    # --- OpSysProfessional use ---
    os_groups = {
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
    df = add_grouped_multihot(df, "OpSysProfessional use", "OS_count", os_groups)

    # --- AIModelsHaveWorkedWith ---
    ai_groups = {
        "AI_OpenAI_Chat": {"openAI GPT (chatbot models)"},
        "AI_Claude_Sonnet": {"Anthropic: Claude Sonnet"},
        "AI_OpenAI_Reasoning": {"openAI Reasoning models"},
        "AI_Gemini_Family": {
            "Gemini (Flash general purpose models)",
            "Gemini (Pro Reasoning models)",
        },
        "AI_OpenAI_Image": {"openAI Image generating models"},
        "AI_OpenWeights_China": {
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
    df = add_grouped_multihot(df, "AIModelsHaveWorkedWith", "AI_count", ai_groups)

    # ==========================================================================
    # 4. ONE-HOT CHO CÁC CỘT ĐÃ GOM NHÓM CỐ ĐỊNH (DevType, Country, Industry)
    # ==========================================================================
    fixed_onehot_cols = ["DevType", "Country", "Industry"]
    df = pd.get_dummies(df, columns=fixed_onehot_cols, dtype=int)

    # Kiểm tra chắc chắn cột đích ConvertedCompYearly vẫn được giữ nguyên (chưa tạo nhãn)
    assert "ConvertedCompYearly" in df.columns, "Thiếu cột ConvertedCompYearly!"
    assert "RemoteWork" in df.columns, "Thiếu cột RemoteWork để xử lý ở bước 6!"

    # ==========================================================================
    # 5. LƯU DỮ LIỆU & FILE CẤU HÌNH JSON
    # ==========================================================================
    OUTPUT_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT_DATA_PATH, index=False)

    encoding_config = {
        "dropped_columns": drop_cols,
        "target_raw_column": "ConvertedCompYearly",
        "deferred_onehot_columns": ["RemoteWork"],
        "ordinal_and_categorical_mappings": {
            "Age_replace": age_replace,
            "Age": age_map,
            "EdLevel": ed_map,
            "DevType": dev_map,
            "OrgSize": org_map,
            "ICorPM": icorpm_map,
            "RemoteWork": remote_map,
            "PurchaseInfluence": purchase_map,
            "Country_replace": country_replace,
            "Country_min_count": country_min_count,
            "Country_kept": keep_countries,
            "Country_high_income_small": sorted(high_income_small),
            "Industry": industry_map,
            "AISelect": ai_select_map,
        },
        "language_encoding": {
            "freq_threshold": lang_freq_threshold,
            "kept_languages": keep_langs,
            "renamed_columns": lang_rename_map,
            "has_other_column": True,
        },
        "multi_select_groups": {
            "DatabaseHaveWorkedWith": {k: sorted(v) for k, v in db_groups.items()},
            "PlatformHaveWorkedWith": {k: sorted(v) for k, v in plat_groups.items()},
            "WebframeHaveWorkedWith": {k: sorted(v) for k, v in web_groups.items()},
            "DevEnvsHaveWorkedWith": {k: sorted(v) for k, v in ide_groups.items()},
            "OfficeStackAsyncHaveWorkedWith": {
                k: sorted(v) for k, v in office_groups.items()
            },
            "OpSysProfessional use": {k: sorted(v) for k, v in os_groups.items()},
            "AIModelsHaveWorkedWith": {k: sorted(v) for k, v in ai_groups.items()},
        },
        "processed_columns": df.columns.tolist(),
    }

    OUTPUT_CONFIG_PATH.write_text(
        json.dumps(encoding_config, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    na_summary = {k: int(v) for k, v in df.isna().sum().items() if v > 0}
    print(f"Hoàn tất bước 5 -> {OUTPUT_DATA_PATH} | Shape: {df.shape}")
    print(f"Các cột còn NaN (chờ xử lý ở bước 6): {json.dumps(na_summary, indent=2)}")
    print(f"Đã lưu cấu hình mã hóa tại: {OUTPUT_CONFIG_PATH}")


if __name__ == "__main__":
    main()
