# GIS Data

##Overview
We are using geographic boundary data because Wildsearch has an interactive map
with boundaries that can be used to query.

The datasets return graphical boundaries (polygons) and information describing
each hunting management area.

Dataset                          Records       Information_returned
Washington GMUs:                 162           GMU number, GMU name, geographic boundary.
Oregon WMUs:                     69            Unit number, unit name, region, geographic boundary.
Eastern Oregon Deer Hunt Areas   43            Hunt area ID, herd range, geographic boundary.
Total	                         274


Example: Washington GMU
{
  "properties": {
    "GMU_Num": 568,
    "GMU_Name": "Washougal"
  },
  "geometry": {
    "type": "Polygon",
    "coordinates": ["..."]
  }
}
 
Example: Oregon WMU
{
  "properties": {
    "UNIT_NUM": 27,
    "UNIT_NAME": "CHETCO",
    "REGION": "WEST"
  },
  "geometry": {
    "type": "Polygon",
    "coordinates": ["..."]
  }
}

Example: Eastern Oregon Deer Hunt Area
{
  "properties": {
    "HuntArea": "JT-02",
    "HerdRange": "Juntura"
  },
  "geometry": {
    "type": "Polygon",
    "coordinates": ["..."]
  }
}


Example: coordinates
"coordinates": [
  [
    [-122.67, 45.63],
    [-122.65, 45.63],
    [-122.65, 45.61],
    [-122.67, 45.61],
    [-122.67, 45.63]
  ]
]

## What the data doesn't tell us
If it's legal to hunt in a specific property.
Where land is private or public.
Which species can be hunted in a area.
Specific hunting seasons or permits needed.
Which webpages in the whoosh index are relevent to the data the area.


## GIS API Sources and Queries

### Washington GMUs (162 records)
**Source:** https://geodataservices.wdfw.wa.gov/arcgis/rest/services/MapServices/HOReferenceService/MapServer/0/query

- Where: `1=1`
- Out Fields: `GMU_Name,GMU_Num`
- Return Geometry: `True`
- Output Spatial Reference: `4326`
- Format: `geoJSON`

### Oregon WMUs (69 records)
**Source:** https://nrimp.dfw.state.or.us/arcgis/rest/services/ODFW_Admin/WildlifeManagementUnits/FeatureServer/0/query

- Where: `1=1`
- Out Fields: `UNIT_NAME,UNIT_NUM,REGION`
- Return Geometry: `True`
- Output Spatial Reference: `4326`
- Format: `geoJSON`

### Eastern Oregon Deer Hunt Areas (43 records)
**Source:** https://nrimp.dfw.state.or.us/arcgis/rest/services/ORHAM/ODFW_Eastern_Oregon_Deer_Hunt_Areas/FeatureServer/0/query

- Where: `1=1`
- Out Fields: `HuntArea,HerdRange`
- Return Geometry: `True`
- Output Spatial Reference: `4326`
- Format: `geoJSON`

## Query Parameter Explanations

- `1=1`: Returns all records.
- `Out Fields`: Selects which attributes to retrieve.
- `Return Geometry`: Includes geographic boundaries.
- `4326`: Uses longitude and latitude coordinates.
- `geoJSON`: Returns data in GeoJSON format.

