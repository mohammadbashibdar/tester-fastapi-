# 🚀 Endpoint Performance Tester API

یک API قدرتمند برای تست کردن عملکرد اندپوینت‌های مختلف با FastAPI و Swagger UI.

## ✨ ویژگی‌ها

- **تست سریع** - تست یک اندپوینت با چند کلیک
- **تست پیشرفته** - تست چندین اندپوینت به صورت همزمان
- **پشتیبانی از همه استک‌ها** - Laravel, Django, FastAPI, Express.js و غیره
- **Swagger UI** - رابط کاربری زیبا و آسان
- **خروجی چندگانه** - JSON, CSV, Markdown
- **تغییر خروجی** - انتخاب کنید فایل تولید شود یا نه
- **آمارگیری دقیق** - RPS, زمان پاسخ, نرخ خطا

## 🚀 راه‌اندازی

### 1. نصب وابستگی‌ها
```bash
pip install -r requirements.txt
```

### 2. اجرای سرور
```bash
python api_server.py
```

### 3. دسترسی به API
- **API Server**: http://localhost:3000
- **Swagger UI**: http://localhost:3000/docs
- **ReDoc**: http://localhost:3000/redoc

## 📖 نحوه استفاده

### تست سریع (Quick Test)

برای تست یک اندپوینت:

```bash
curl -X POST "http://localhost:3000/api/quick-test" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://api.example.com/users",
    "method": "GET",
    "concurrent_requests": 3,
    "test_duration_seconds": 10,
    "generate_files": false
  }'
```

### تست پیشرفته (Test Suite)

برای تست چندین اندپوینت:

```bash
curl -X POST "http://localhost:3000/api/test-suite" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "My API Test",
    "base_url": "https://api.example.com",
    "concurrent_requests": 5,
    "test_duration_seconds": 30,
    "generate_files": true,
    "endpoints": [
      {
        "name": "Get Users",
        "url": "/users",
        "method": "GET",
        "headers": {"Authorization": "Bearer token"},
        "expected_status_code": 200
      },
      {
        "name": "Create User",
        "url": "/users",
        "method": "POST",
        "headers": {"Content-Type": "application/json"},
        "json_data": {"name": "Test User"},
        "expected_status_code": 201
      }
    ]
  }'
```

## 🔧 پارامترهای مهم

### Quick Test
- `url` - آدرس کامل اندپوینت
- `method` - نوع درخواست (GET, POST, PUT, DELETE, PATCH)
- `concurrent_requests` - تعداد درخواست‌های همزمان (1-50)
- `test_duration_seconds` - مدت زمان تست (1-300 ثانیه)
- `generate_files` - تولید فایل خروجی (true/false)

### Test Suite
- `name` - نام تست
- `base_url` - آدرس پایه API
- `endpoints` - لیست اندپوینت‌ها
- `concurrent_requests` - درخواست‌های همزمان (1-100)
- `test_duration_seconds` - مدت زمان تست (1-3600 ثانیه)
- `generate_files` - تولید فایل خروجی

## 📊 نتایج تست

### پاسخ API شامل:
- **آمار کلی**: تعداد درخواست‌ها، نرخ موفقیت، RPS
- **آمار هر اندپوینت**: زمان پاسخ، نرخ خطا، کدهای وضعیت
- **آمارگیری دقیق**: میانگین، میانه، P95, P99

### مثال پاسخ:
```json
{
  "success": true,
  "message": "Test completed successfully",
  "test_id": "quick_20240922_140535",
  "results": {
    "suite_name": "Quick Test",
    "total_requests": 10,
    "total_successful_requests": 10,
    "overall_requests_per_second": 2.5,
    "overall_error_rate": 0.0,
    "endpoint_results": [
      {
        "endpoint_name": "Get Users",
        "average_response_time_ms": 250.5,
        "requests_per_second": 2.5,
        "error_rate": 0.0,
        "status_codes": {"200": 10}
      }
    ]
  }
}
```

## 🌐 استفاده از Swagger UI

1. به آدرس http://localhost:3000/docs بروید
2. روی endpoint مورد نظر کلیک کنید
3. "Try it out" را کلیک کنید
4. پارامترها را وارد کنید
5. "Execute" را کلیک کنید

## 📁 فایل‌های خروجی

اگر `generate_files: true` باشد، فایل‌های زیر تولید می‌شوند:
- `test_results_[timestamp].json` - نتایج کامل JSON
- `test_results_[timestamp].csv` - نتایج CSV
- `test_report_[timestamp].md` - گزارش Markdown

## 🔍 API Endpoints

- `GET /` - اطلاعات کلی API
- `POST /api/quick-test` - تست سریع
- `POST /api/test-suite` - تست پیشرفته
- `GET /api/test-history` - تاریخچه تست‌ها
- `GET /api/test/{test_id}` - نتیجه تست خاص
- `DELETE /api/test/{test_id}` - حذف نتیجه تست
- `GET /api/health` - وضعیت سرور

## 🛠️ تست با استک‌های مختلف

### Laravel API
```json
{
  "url": "http://localhost:8000/api/users",
  "method": "GET",
  "headers": {
    "Authorization": "Bearer your-laravel-token",
    "Accept": "application/json"
  }
}
```

### Django REST API
```json
{
  "url": "http://localhost:8000/api/users/",
  "method": "GET",
  "headers": {
    "Authorization": "Token your-django-token"
  }
}
```

### Express.js API
```json
{
  "url": "http://localhost:3000/api/users",
  "method": "GET",
  "headers": {
    "Authorization": "Bearer your-express-token"
  }
}
```

### FastAPI
```json
{
  "url": "http://localhost:8000/users",
  "method": "GET",
  "headers": {
    "Authorization": "Bearer your-fastapi-token"
  }
}
```

## 🚨 نکات مهم

1. **پورت 3000** - سرور روی پورت 3000 اجرا می‌شود
2. **CORS** - برای استفاده از مرورگر، CORS تنظیم شده
3. **Timeout** - timeout پیش‌فرض 30 ثانیه است
4. **Logs** - لاگ‌ها در پوشه `logs/` ذخیره می‌شوند
5. **Memory** - نتایج تست در حافظه ذخیره می‌شوند

## 🔧 تنظیمات پیشرفته

برای تغییر پورت:
```bash
uvicorn api_server:app --host 0.0.0.0 --port 8080
```

برای اجرا در production:
```bash
uvicorn api_server:app --host 0.0.0.0 --port 3000 --workers 4
```
