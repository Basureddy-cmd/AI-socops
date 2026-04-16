#!/usr/bin/env python3
"""
Fix Frontend API URLs
Replace all hardcoded localhost:5000 URLs with API_BASE_URL import
"""

import os
import re
import glob

def fix_file(file_path):
    """Fix API URLs in a single file"""
    
    print(f"Processing: {file_path}")
    
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    original_content = content
    
    # Check if API_BASE_URL import already exists
    has_api_import = 'API_BASE_URL' in content
    
    # Add import if not present and file has localhost:5000
    if 'localhost:5000' in content and not has_api_import:
        # Find the import section
        import_pattern = r"(import React[^;]*;)"
        match = re.search(import_pattern, content)
        
        if match:
            # Add API import after React import
            new_import = match.group(1) + "\nimport { API_BASE_URL } from '../config/api';"
            content = content.replace(match.group(1), new_import)
            print(f"  ✅ Added API_BASE_URL import")
        else:
            # Add at the beginning if no React import found
            content = "import { API_BASE_URL } from '../config/api';\n" + content
            print(f"  ✅ Added API_BASE_URL import at beginning")
    
    # Replace all localhost:5000 URLs
    url_pattern = r'http://localhost:5000(/api/[^`"\']*)'
    
    def replace_url(match):
        api_path = match.group(1)
        return f'${{API_BASE_URL}}{api_path}'
    
    new_content = re.sub(url_pattern, replace_url, content)
    
    # Count replacements
    replacements = len(re.findall(url_pattern, content))
    
    if replacements > 0:
        print(f"  ✅ Replaced {replacements} localhost URLs")
    
    # Write back if changed
    if new_content != original_content:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(new_content)
        print(f"  💾 File updated")
        return True
    else:
        print(f"  ⏭️  No changes needed")
        return False

def main():
    """Main function"""
    
    print("🔧 Fixing Frontend API URLs")
    print("=" * 50)
    
    # Find all JSX files in frontend/src
    jsx_files = glob.glob("frontend/src/**/*.jsx", recursive=True)
    js_files = glob.glob("frontend/src/**/*.js", recursive=True)
    
    all_files = jsx_files + js_files
    
    if not all_files:
        print("❌ No frontend files found!")
        return
    
    print(f"Found {len(all_files)} files to process")
    
    updated_files = 0
    
    for file_path in all_files:
        # Skip node_modules
        if 'node_modules' in file_path:
            continue
            
        # Skip config files we created
        if 'config/api.js' in file_path:
            continue
        
        if fix_file(file_path):
            updated_files += 1
    
    print("\n" + "=" * 50)
    print(f"📊 Summary:")
    print(f"   Files processed: {len(all_files)}")
    print(f"   Files updated: {updated_files}")
    
    if updated_files > 0:
        print("\n✅ Frontend URLs fixed!")
        print("🔄 Restart your frontend development server:")
        print("   cd frontend && npm run dev")
    else:
        print("\n⏭️  No files needed updating")

if __name__ == "__main__":
    main()