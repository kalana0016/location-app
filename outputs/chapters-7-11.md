# Safe To Go — Presentation Notes (Sections 7–11)

## 7. System Architecture

- **Mobile app:** React Native, Expo, and TypeScript.
- **User flow:** Sign in → Search destination → Choose route → Navigate.
- **Navigation:** GPS location, map display, route guidance, and traffic information.
- **Safety features:** Weather, speed, and rest-break alerts; incident reporting.
- **Connected services:** Supabase, OSRM/Google/TomTom, Photon, and Open-Meteo.

## 8. Development and Technologies

| Technology | Why it was used |
|---|---|
| React Native + Expo | Build one mobile app for Android and iOS. |
| TypeScript | Define route and data interfaces to keep information consistent. |
| Supabase | Track route usage to help distribute drivers across routes. |
| `react-native-maps` + Expo Location | Display maps and access the user's GPS location. |
| OSRM / Google Directions / TomTom | Calculate routes and suggest alternative paths. |
| Photon | Search for places and destinations. |
| Open-Meteo | Get weather data for driving alerts. |

## 9. Testing and Evaluation

35 automated functional tests were passed: 20 unit tests and 15 integration tests, covering route calculations and selected place, weather, and database functions. Performance testing and user evaluation have not yet been conducted.

## 10. Results and Findings

- The app detected the user's location and displayed it on the map.
- Traffic conditions were identified and shown on the route.
- Weather warnings were displayed as notifications when hazardous conditions were detected.
- The app suggested alternative routes to the destination.
- Automated tests also passed for selected route and service functions.

## 11. Conclusion, Limitations and Future Work

### Limitations

- Free routing APIs may have limited features or availability; premium APIs can be expensive.
- The system has not been evaluated with many active users during peak hours.
- Some small or narrow roads may not be identified accurately.

### Future Work

- Use premium routing APIs to improve route accuracy, subject to cost and availability.
- Develop and release a polished production-ready mobile app.
- Grow the daily active user base and provide useful route updates.
- Add map warnings for locations with a high risk of accidents or other hazards.

