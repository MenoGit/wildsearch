import {LeafletMap, TileLayer, GeoJSON, Polygon} from 'leaflet';
import { searchRegion } from './search.js';

const mapBounds = [
    [41.99, -124.85], // Southwest corner
    [49.05, -116.46]  // Northeast corner
];

const map = new LeafletMap('map', {
    maxBounds: mapBounds,
    maxBoundsViscosity: 1.0,
    zoomAnimation: true 
});
map.fitBounds(mapBounds);

map.setMinZoom(map.getZoom());

new TileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution: '&copy; OpenStreetMap contributors'
}).addTo(map);

const washingtonResponse = await fetch('/api/gis/washington');
const washingtonData = await washingtonResponse.json();
const washingtonGmuLayer = new GeoJSON(washingtonData, {
    style: {
        color: "#477A62",
        weight: 1.5,
        fillColor: "#6C9B80",
        fillOpacity: 0.12
    },

    onEachFeature(feature, layer) {

        const number = feature.properties.GMU_Num;
        const name = feature.properties.GMU_Name;

        const query = `GMU ${number}`;

        layer.bindPopup(`
            <strong>GMU ${number} - ${name}</strong>
            <p><a href="#" class="region-search">Search this GMU</a></p>
        `);

        layer.on("popupopen", function(event) {
            const popupElement = event.popup.getElement();
            const searchLink = popupElement.querySelector(".region-search");

            searchLink.addEventListener("click", function(event) {
                event.preventDefault();
                searchRegion(query, "washington");
            });
        });



        layer.bindTooltip(`GMU ${number} - ${name}`, {
            permanent: false,
            direction: "center",
            className: "gmu-label"
        });
        
        layer.on("pointerover", function() {
            layer.setStyle({
                color: "#D68A42",
                weight: 3,
                fillColor: "#D68A42",
                fillOpacity: 0.35
            });

            const tooltip = layer.getTooltip();

            if (tooltip && tooltip.getElement()) {
                tooltip.getElement().classList.add("highlighted");
            }
        });

        layer.on("pointerout", function() {
            layer.setStyle({
                color: "#477A62",
                weight: 1.5,
                fillColor: "#6C9B80",
                fillOpacity: 0.12
            });

            const tooltip = layer.getTooltip();

            if (tooltip && tooltip.getElement()) {
                tooltip.getElement().classList.remove("highlighted");
            }
        });

    }

});

washingtonGmuLayer.addTo(map);

const oregonResponse = await fetch('/api/gis/oregon');
const oregonData = await oregonResponse.json();
const oregonGmuLayer = new GeoJSON(oregonData, {
    style: {
        color: "#477A62",
        weight: 1.5,
        fillColor: "#6C9B80",
        fillOpacity: 0.12
    },

    onEachFeature(feature, layer) {

        const number = feature.properties.UNIT_NUM;
        const name = feature.properties.UNIT_NAME;

        const query = `${name} hunting Oregon`;

        layer.bindPopup(`
            <strong>WMU ${number} - ${name}</strong>
            <p><a href="#" class="region-search">Search this WMU</a></p>
        `);

        layer.on("popupopen", function(event) {
            const popupElement = event.popup.getElement();
            const searchLink = popupElement.querySelector(".region-search");

            searchLink.addEventListener("click", function(event) {
                event.preventDefault();
                searchRegion(query, "oregon");
            });
        });




        layer.bindTooltip(`WMU ${number} - ${name}`, {
            permanent: false,
            direction: "center",
            className: "gmu-label"
        });

        
        layer.on("pointerover", function() {
            layer.setStyle({
                color: "#D68A42",
                weight: 3,
                fillColor: "#D68A42",
                fillOpacity: 0.35
            });

            const tooltip = layer.getTooltip();

            if (tooltip && tooltip.getElement()) {
                tooltip.getElement().classList.add("highlighted");
            }
        });

        layer.on("pointerout", function() {
            layer.setStyle({
                color: "#477A62",
                weight: 1.5,
                fillColor: "#6C9B80",
                fillOpacity: 0.12
            });

            const tooltip = layer.getTooltip();

            if (tooltip && tooltip.getElement()) {
                tooltip.getElement().classList.remove("highlighted");
            }
        });

    }
});

oregonGmuLayer.addTo(map);


function updateLabels() {
    const zoom = map.getZoom();

    const layers = [washingtonGmuLayer, oregonGmuLayer];

    for (const group of layers) {
        group.eachLayer(function(layer) {
            if (zoom >= 9) {
                layer.openTooltip();
            } else {
                layer.closeTooltip();
            }
        });
    }
}

map.on("zoomend", updateLabels);
updateLabels();





const worldBounds = [
    [-90, -180],
    [-90, 180],
    [90, 180],
    [90, -180]
];

const maskCoordinates = [worldBounds];

// Washington boundaries
for (const feature of washingtonData.features) {
    const coordinates = feature.geometry.coordinates;

    for (const ring of coordinates) {
        const boundary = [];

        for (const point of ring) {
            boundary.push([point[1], point[0]]);
        }

        maskCoordinates.push(boundary);
    }
}

// Oregon boundaries
for (const feature of oregonData.features) {
    const coordinates = feature.geometry.coordinates;

    for (const ring of coordinates) {
        const boundary = [];

        for (const point of ring) {
            boundary.push([point[1], point[0]]);
        }

        maskCoordinates.push(boundary);
    }
}

const mask = new Polygon(maskCoordinates, {
    stroke: false,
    fillColor: "#F5F3EC",
    fillOpacity: 1,
    fillRule: "evenodd",
    interactive: false
});

mask.addTo(map);

// Keep the GMU/WMU outlines visible above the mask
washingtonGmuLayer.bringToFront();
oregonGmuLayer.bringToFront();





