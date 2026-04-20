import google.generativeai as genai

genai.configure(api_key="AIzaSyAGvgIYJrdYihl8tTJ20A2C8dz3sNbq9Bk")

print("Available models that support generateContent:")
print("=" * 60)
for model in genai.list_models():
    if 'generateContent' in [m for m in model.supported_generation_methods]:
        print(f"  {model.name}")
