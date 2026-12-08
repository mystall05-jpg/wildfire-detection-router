class WildfireDetectionRouter:
    """
    ClimateTech / Disaster Response engine for detecting wildfires
    and routing emergency alerts based on sensor readings.
    """
    
    def __init__(self):
        self.history = []

    def detect_fire(self, reading: dict) -> str:
        """Detects fire risk based on temperature, humidity, smoke, and wind."""
        score = 0
        if reading.get("temp_c", 0) > 35: score += 0.3
        if reading.get("humidity", 100) < 20: score += 0.25
        if reading.get("smoke_ppm", 0) > 500: score += 0.35
        if reading.get("wind_kmh", 0) > 25: score += 0.1
        
        if score >= 0.7:
            return "HIGH_RISK"
        elif score >= 0.4:
            return "MEDIUM_RISK"
        return "LOW_RISK"

    def priority_score(self, reading: dict) -> float:
        """Calculates a 0.0 to 1.0 priority score."""
        t = reading.get("temp_c", 0) / 50
        h = (100 - reading.get("humidity", 100)) / 100
        s = reading.get("smoke_ppm", 0) / 1500
        return round(min(1.0, (t + h + s) / 2), 2)

    def route_alert(self, risk: str, location: str) -> str:
        """Routes the alert to the appropriate emergency services."""
        if risk == "HIGH_RISK":
            return f"ALERT fire_station + forestry + {location} : evacuate zone"
        if risk == "MEDIUM_RISK":
            return f"WATCH forestry + {location}"
        return f"OK no action {location}"

    def list_references(self, location: str) -> list:
        """Returns a list of past risk levels for a given location."""
        return [r for r in self.history if r["location"] == location]

    def verify_reference(self, location: str, risk: str) -> bool:
        """Verifies if a location has had a specific risk level."""
        return any(r["location"] == location and r["risk"] == risk for r in self.history)

    def score_document(self, reading: dict, location: str) -> dict:
        """Processes a reading, routes it, and logs it to history."""
        risk = self.detect_fire(reading)
        priority = self.priority_score(reading)
        alert = self.route_alert(risk, location)
        
        record = {"location": location, "risk": risk, "priority": priority, "alert": alert}
        self.history.append(record)
        
        return record

# Alias for the Prometheus Pipeline Grader
Invention = WildfireDetectionRouter
