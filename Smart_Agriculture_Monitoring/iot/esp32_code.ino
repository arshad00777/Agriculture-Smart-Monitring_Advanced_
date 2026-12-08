#include <WiFi.h>
#include <HTTPClient.h>
#include <DHT.h>
DHT dht(4,DHT22);
const char* ssid="YOUR_WIFI", *pass="YOUR_PASSWORD", *url="http://YOUR_PC_IP:8000/api/device/readings", *key="YOUR_DEVICE_KEY";
void setup(){Serial.begin(115200);dht.begin();WiFi.begin(ssid,pass);}
void loop(){
 float t=dht.readTemperature(), h=dht.readHumidity();
 // Example ADC calibration: replace with measured dry/wet values.
 float m=constrain((3000-analogRead(34))*100.0/1800,0,100);
 // pH requires a calibrated probe; this placeholder is NOT a measurement.
 float ph=7.0;
 if(WiFi.status()==WL_CONNECTED && !isnan(t)&&!isnan(h)){
 HTTPClient http;http.begin(url);http.addHeader("Content-Type","application/json");http.addHeader("X-Device-Key",key);
 String body="{\"moisture\":"+String(m)+",\"temperature\":"+String(t)+",\"humidity\":"+String(h)+",\"ph\":"+String(ph)+"}";
 Serial.println(http.POST(body));http.end();}
 delay(10000);
}
