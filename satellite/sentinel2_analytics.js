/*
================================================================================
  SENTINEL-2 AGRICULTURAL ANALYTICS  —  Google Earth Engine (JavaScript API)
================================================================================
  Module 10 of the Agri-Intelligence platform: satellite crop analytics.

  Run this in the GEE Code Editor:  https://code.earthengine.google.com
  (requires a free Google Earth Engine account).

  Produces, for a chosen Area of Interest (AOI) and date range:
    1. NDVI (vegetation vigour)
    2. Crop-health classification (Poor / Moderate / Healthy) + area statistics
    3. NDWI/NDMI water-stress classification (High / Moderate / Low)
    4. True-colour composite + all analytical layers with legends
    5. Exports of NDVI, crop-health and water-stress rasters to Google Drive

  SENTINEL-2 BANDS USED (Surface Reflectance, scaled by 1/10000):
    B2  Blue   (10 m)  — true-colour
    B3  Green  (10 m)  — true-colour
    B4  Red    (10 m)  — chlorophyll absorption; NDVI denominator
    B8  NIR    (10 m)  — leaf structure / biomass; NDVI & NDMI numerator
    B11 SWIR-1 (20 m)  — leaf & soil moisture; NDMI (water stress)
    QA60 / SCL         — cloud & cirrus masking
================================================================================
*/

// ----------------------------------------------------------------------------
// 0.  AREA OF INTEREST (AOI)  —  REPLACE with your field/region.
//     Default: a small agricultural rectangle near Hyderabad, India.
//     Tip: draw a polygon with the geometry tools and rename it `aoi`.
// ----------------------------------------------------------------------------
var aoi = ee.Geometry.Rectangle([78.40, 17.30, 78.55, 17.45]);

// Date window. A ~2-month window gives enough cloud-free scenes to composite.
var START = '2024-01-01';
var END   = '2024-03-01';

Map.centerObject(aoi, 12);   // centre the map on the AOI


// ----------------------------------------------------------------------------
// 1.  LOAD SENTINEL-2 SURFACE REFLECTANCE + CLOUD FILTERING
// ----------------------------------------------------------------------------

// QA60 bitmask cloud mask: bit 10 = opaque clouds, bit 11 = cirrus.
// We keep only pixels where BOTH bits are 0 (clear), and rescale to reflectance.
function maskS2clouds(image) {
  var qa = image.select('QA60');
  var cloudBitMask = 1 << 10;     // dense clouds
  var cirrusBitMask = 1 << 11;    // thin cirrus
  var mask = qa.bitwiseAnd(cloudBitMask).eq(0)
               .and(qa.bitwiseAnd(cirrusBitMask).eq(0));
  // Divide by 10000 -> surface reflectance in [0,1]; copy the timestamp.
  return image.updateMask(mask)
              .divide(10000)
              .copyProperties(image, ['system:time_start']);
}

// Use the HARMONIZED SR collection (consistent processing baseline over time).
var s2 = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
  .filterBounds(aoi)                                      // spatial filter
  .filterDate(START, END)                                 // temporal filter
  .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 30))    // scene-level cloud filter
  .map(maskS2clouds);                                     // per-pixel cloud mask

print('Number of cloud-filtered scenes:', s2.size());

// Median composite reduces residual cloud/shadow noise and fills gaps.
var composite = s2.median().clip(aoi);


// ----------------------------------------------------------------------------
// 2.  NDVI  =  (B8 - B4) / (B8 + B4)
//     Normalized Difference Vegetation Index. Range [-1, 1].
//     High NDVI -> dense, healthy, photosynthetically active vegetation.
// ----------------------------------------------------------------------------
var ndvi = composite.normalizedDifference(['B8', 'B4']).rename('NDVI');

// Red -> Yellow -> Green palette: red = bare/stressed, green = vigorous.
var ndviVis = {
  min: 0.0, max: 0.8,
  palette: ['#d73027', '#fee08b', '#1a9850']  // red, yellow, green
};
Map.addLayer(ndvi, ndviVis, 'NDVI');


// ----------------------------------------------------------------------------
// 3.  CROP-HEALTH CLASSIFICATION (from NDVI)
//     Class 1 Poor      : NDVI < 0.2   (bare soil / severely stressed)
//     Class 2 Moderate  : 0.2 <= NDVI < 0.5
//     Class 3 Healthy   : NDVI >= 0.5  (vigorous canopy)
//     Thresholds are typical for row crops — tune per crop & growth stage.
// ----------------------------------------------------------------------------
var health = ee.Image(1)                       // start at class 1 (Poor)
  .where(ndvi.gte(0.2).and(ndvi.lt(0.5)), 2)   // Moderate
  .where(ndvi.gte(0.5), 3)                      // Healthy
  .clip(aoi)
  .rename('health')
  .updateMask(ndvi.mask());                     // keep only valid (clear) pixels

var healthVis = {
  min: 1, max: 3,
  palette: ['#d73027', '#fdae61', '#1a9850']   // poor=red, moderate=orange, healthy=green
};
Map.addLayer(health, healthVis, 'Crop Health');

// --- Area statistics per health class (hectares) ---
// pixelArea() gives m^2/pixel; sum within each class, convert to hectares.
var areaImage = ee.Image.pixelArea().divide(10000).addBands(health);
var areaByClass = areaImage.reduceRegion({
  reducer: ee.Reducer.sum().group({groupField: 1, groupName: 'class'}),
  geometry: aoi,
  scale: 10,
  maxPixels: 1e13
});
print('Crop-health area by class (ha) [1=Poor,2=Moderate,3=Healthy]:', areaByClass);


// ----------------------------------------------------------------------------
// 4.  WATER STRESS  —  NDMI / Gao's NDWI  =  (B8 - B11) / (B8 + B11)
//     NIR (B8) responds to leaf structure; SWIR-1 (B11) is absorbed by water
//     in leaves. When canopy moisture drops, SWIR reflectance rises and the
//     index falls -> lower NDMI = drier vegetation = higher water stress.
//     (Note: this is the vegetation-moisture index, not McFeeters open-water NDWI.)
// ----------------------------------------------------------------------------
var ndmi = composite.normalizedDifference(['B8', 'B11']).rename('NDMI');

var ndmiVis = {
  min: -0.2, max: 0.6,
  palette: ['#a50026', '#fee08b', '#313695']  // dry(red) -> moist(blue)
};
Map.addLayer(ndmi, ndmiVis, 'NDMI (moisture)');

// Water-stress classes (inverse of moisture):
//   Class 1 High stress    : NDMI < 0.0
//   Class 2 Moderate stress : 0.0 <= NDMI < 0.2
//   Class 3 Low stress      : NDMI >= 0.2
var stress = ee.Image(1)
  .where(ndmi.gte(0.0).and(ndmi.lt(0.2)), 2)
  .where(ndmi.gte(0.2), 3)
  .clip(aoi)
  .rename('stress')
  .updateMask(ndmi.mask());

var stressVis = {
  min: 1, max: 3,
  palette: ['#d73027', '#fee08b', '#4575b4']  // high=red, moderate=yellow, low=blue
};
Map.addLayer(stress, stressVis, 'Water Stress');

// Area statistics per water-stress class (hectares).
var stressArea = ee.Image.pixelArea().divide(10000).addBands(stress);
var stressByClass = stressArea.reduceRegion({
  reducer: ee.Reducer.sum().group({groupField: 1, groupName: 'class'}),
  geometry: aoi,
  scale: 10,
  maxPixels: 1e13
});
print('Water-stress area by class (ha) [1=High,2=Moderate,3=Low]:', stressByClass);


// ----------------------------------------------------------------------------
// 5.  TRUE-COLOUR (RGB) COMPOSITE  —  B4 (Red), B3 (Green), B2 (Blue)
// ----------------------------------------------------------------------------
var trueColorVis = {bands: ['B4', 'B3', 'B2'], min: 0.0, max: 0.3};
Map.addLayer(composite, trueColorVis, 'True Colour (RGB)');


// ----------------------------------------------------------------------------
// 6.  MAP LEGENDS  (UI panels)
// ----------------------------------------------------------------------------
function makeLegend(title, names, colors) {
  var panel = ui.Panel({style: {padding: '8px', position: 'bottom-left'}});
  panel.add(ui.Label(title, {fontWeight: 'bold', fontSize: '13px', margin: '0 0 4px 0'}));
  names.forEach(function (name, i) {
    var box = ui.Label('', {backgroundColor: colors[i], padding: '8px', margin: '2px'});
    var label = ui.Label(name, {margin: '4px 6px'});
    panel.add(ui.Panel([box, label], ui.Panel.Layout.Flow('horizontal')));
  });
  return panel;
}

Map.add(makeLegend('Crop Health',
  ['Poor', 'Moderate', 'Healthy'], ['#d73027', '#fdae61', '#1a9850']));
Map.add(makeLegend('Water Stress',
  ['High', 'Moderate', 'Low'], ['#d73027', '#fee08b', '#4575b4']));


// ----------------------------------------------------------------------------
// 7.  EXPORT RASTERS TO GOOGLE DRIVE
//     Run the tasks from the 'Tasks' tab after executing the script.
//     scale 10 m, EPSG:4326. Increase maxPixels for very large AOIs.
// ----------------------------------------------------------------------------
Export.image.toDrive({
  image: ndvi.toFloat(),
  description: 'Sentinel2_NDVI',
  folder: 'GEE_Agri_Exports',
  region: aoi,
  scale: 10,
  crs: 'EPSG:4326',
  maxPixels: 1e13
});

Export.image.toDrive({
  image: health.toByte(),
  description: 'Sentinel2_CropHealth',
  folder: 'GEE_Agri_Exports',
  region: aoi,
  scale: 10,
  crs: 'EPSG:4326',
  maxPixels: 1e13
});

Export.image.toDrive({
  image: stress.toByte(),
  description: 'Sentinel2_WaterStress',
  folder: 'GEE_Agri_Exports',
  region: aoi,
  scale: 10,
  crs: 'EPSG:4326',
  maxPixels: 1e13
});

print('Done. Open the Tasks tab to run the three Drive exports.');
