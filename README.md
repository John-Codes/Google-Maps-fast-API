# Google Maps Fast API Wrapper

A lightweight FastAPI wrapper for Google Maps API endpoints with rate limiting and email alerts.

## Features

- **Reverse Geocoding**: Convert latitude/longitude to street addresses
- **Forward Geocoding**: Convert addresses to latitude/longitude coordinates
- **Directions API**: Get route directions with waypoint support
- **Rate Limiting**: Built-in rate limiting with email alerts
- **CORS Support**: Configurable CORS for web applications
- **Health Check**: Simple endpoint to verify service availability

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Copy the example environment file and configure your API keys:

```bash
cp .env.example .env
```

Edit `.env` with your actual API keys:

```env
GOOGLE_MAPS_API_KEY=your_google_maps_api_key_here
RESEND_API_KEY=your_resend_api_key_here
ADMIN_EMAIL=your_admin_email@example.com
ENV=dev
```

### 3. Run the Server

```bash
python main.py
```

The server will start on `http://localhost:8008`

## API Endpoints

### Health Check
```
GET /health
```
Returns service status.

### Reverse Geocoding
```
GET /geocode?lat=29.4241&lng=-98.4936
```
Converts coordinates to street address.

### Forward Geocoding
```
GET /forward-geocode?address=1600 Amphitheatre Parkway, Mountain View, CA
```
Converts address to coordinates.

### Directions with Waypoints
```
GET /directions?origin=29.4241,-98.4936&destination=29.4260,-98.4861&waypoints=29.4250,-98.4890
```
Gets route directions with optional waypoints.

## Rate Limiting

- **Geocoding**: 50 requests per day per IP
- **Forward Geocoding**: 500 requests per day per IP  
- **Directions**: 500 requests per day per IP

When limits are exceeded, users receive a 429 status code and an email alert is sent to the admin.

## Environment Configuration

### Development Mode
Set `ENV=dev` in your `.env` file:
- Allows all origins (`*`)
- Disables credentials for CORS

### Production Mode
Set `ENV=prod` and configure `CORS_ALLOWED_ORIGINS`:
- Restricts CORS to specified domains
- Enables credentials for CORS

Example production configuration:
```env
ENV=prod
CORS_ALLOWED_ORIGINS=https://yourdomain.com,https://www.yourdomain.com
```

## Testing

Run the test suite:

```bash
python test.py
```

This will test all endpoints and demonstrate the rate limiting functionality.

## Requirements

- Python 3.8+
- FastAPI
- httpx
- slowapi
- python-dotenv
- resend
- uvicorn

## License

MIT License - feel free to use this in your projects!

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request