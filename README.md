# **ABN Lookup CLI**

A clean, terminal-based utility to fetch and display Australian Business Number (ABN) details, including entity status, GST registration, and historical business names.

## **Prerequisites**

* **Python 3.10+**  
* **uv**: (Recommended) A fast Python package installer and resolver.  
* **ABR GUID**: You need an authentication GUID from the Australian Business Register. Request one here: [https://abr.business.gov.au/Webservices/Registration](https://abr.business.gov.au/Webservices/Registration).

## **Setup**

1. Create a .env file in the same directory as the script:

```
ABR_GUID=your-guid-goes-here
```

## **Running the Script**

### **Using uv (Recommended)**

You don't need to create a virtual environment or install dependencies manually. uv reads the metadata at the top of the script and handles everything:

```shell
# Run and provide ABN via prompt
uv run abn_lookup.py

# Run with ABN as an argument
uv run abn_lookup.py 51824753556
```

### **Using standard Python**

If you don't use uv, you must install dependencies manually:

```shell
pip install requests python-dotenv
python abn_lookup.py 51824753556
```

## **Creating a Command Shortcut (Alias)**

To run this from anywhere by simply typing abn \<number\>, follow these steps:

#### **Windows (PowerShell)**

1. Open your PowerShell profile: notepad $PROFILE  
2. Add the following line at the end: function abn { uv run "C:\\path\\to\\your\\script\\abn\_lookup.py" $args }  
3. Restart PowerShell or run . $PROFILE.

#### **Linux/macOS (Bash or Zsh)**

1. Open your config file: nano \~/.bashrc or nano \~/.zshrc  
2. Add the following alias (use the absolute path to your script): alias abn='uv run /absolute/path/to/abn\_lookup.py'  
3. Reload the config: source \~/.bashrc (or .zshrc).

Now you can simply run:  
abn 51824753556  
---

### **Quick Reference: How uv works here**

Because your script starts with:

```py
# /// script
# dependencies = [
#   "requests",
#   "python-dotenv",
# ]
# ///
```

uv creates a temporary, isolated environment every time you run it. It checks if requests and python-dotenv are cached; if not, it downloads them in seconds, runs your code, and keeps your global Python installation clean. It's essentially "zero-config" development.