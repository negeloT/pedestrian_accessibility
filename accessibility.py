import osmnx as ox
import geopandas as gpd
import networkx as nx
from shapely.geometry import Polygon
import scipy
import alphashape

file = "Bars_Kokshetau.geojson" # Точечный слой исследуемых объектов
roi_file = "AOI_Bars.geojson" # Площадная территория для расчета зон доступности
projected_crs = "EPSG:32642"  # UTM зона 42N

output_isochrones = "output_isochrones.geojson"
output_isochrones_union = "output_isochrones_union.geojson"

points = gpd.read_file(file).to_crs(epsg=4326)  # OSMNX работает в WGS84
roi_area = gpd.read_file(roi_file).to_crs(epsg=4326)
points["id"] = points.index

roi_polygon = roi_area.geometry.union_all()
G = ox.graph_from_polygon(roi_polygon, network_type="walk")

isochrones = []
travel_time = 5  # время в пути в минутах
walk_speed = 5  # км/ч (средняя скорость пешехода)
travel_distance = travel_time / 60 * walk_speed * 1000

for index, point in points.iterrows():
    x, y = point.geometry.x, point.geometry.y
    nearest_node = ox.distance.nearest_nodes(G, x, y)
    subgraph = nx.ego_graph(G, nearest_node, radius=travel_distance, distance="length")
    nodes, edges = ox.graph_to_gdfs(subgraph, nodes=True, edges=True)

    #1 - Convex_hull
    # edges = edges.to_crs(projected_crs)
    # isochrone_polygon = edges.union_all().convex_hull

    #2 - Buffer
    edges = edges.to_crs(projected_crs)
    edges_buffer = edges.buffer(50)
    isochrone_polygon = edges_buffer.union_all()

    isochrone_gdf = gpd.GeoDataFrame(geometry=[isochrone_polygon], crs=projected_crs)
    isochrone_gdf = isochrone_gdf.to_crs(epsg=4326)
    isochrones.append({
        "geometry": isochrone_gdf.geometry[0],
        "id": point.get("id", index)
    })

isochrones_gdf = gpd.GeoDataFrame(isochrones, crs="EPSG:4326").to_crs(epsg=32642)
isochrones_gdf.to_file(output_isochrones, driver="GeoJSON")
combined_isochrone = isochrones_gdf.union_all()
combined_isochrone_gdf = gpd.GeoDataFrame(geometry=[combined_isochrone], crs=isochrones_gdf.crs)
combined_isochrone_gdf.to_file(output_isochrones_union, driver="GeoJSON")