def recommend(ph,temperature,humidity):
 if not 0<=ph<=14 or not 0<=humidity<=100: return {'crop':'Invalid input','method':'rules'}
 crop='Rice' if humidity>=70 and temperature>=24 and 5<=ph<=7.5 else 'Wheat' if temperature<=25 and 6<=ph<=8 else 'Maize' if 5.5<=ph<=7.5 else 'Consult soil specialist'
 return {'crop':crop,'method':'Illustrative rules, not a trained model or agronomic advice'}
