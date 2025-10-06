import google.generativeai as genai

# Ganti dengan API Key Anda yang baru dan aman
API_KEY = "AIzaSyCxEnxilIuf23m6bq49uhWNdg3aAR-0Hqo"

genai.configure(api_key=API_KEY)

print("Mencari model yang tersedia untuk Anda...")
print("-----------------------------------------")

# Perintah ini akan meminta daftar semua model yang bisa diakses oleh API Key Anda
# Kita juga akan memfilter hanya model yang mendukung metode 'generateContent'
for model in genai.list_models():
  if 'generateContent' in model.supported_generation_methods:
    print(model.name)