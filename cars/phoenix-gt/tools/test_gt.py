"""Offline tests. Generated audit fixtures never represent gameplay."""
from pathlib import Path
from tempfile import TemporaryDirectory
import itertools
import json
import zipfile
import unittest
import numpy as np
from body import build
from geometry import linear
from identity import CAR, ROOT, key, check
from probe import compare
from render import load
from forge import project_data, PANELS, HUBS
from stores import OUT, palm_slot, palm_rows, panda_rows
from PIL import Image
from cabin import CUSHION, EYE, HUB, TILT
from fit import observations, envelope


class IdentityTests(unittest.TestCase):
    def test_measurements(self):
        for preset in CAR["presets"]:
            np.testing.assert_allclose(envelope(ROOT/"art"/f"{preset}.glb"),
                                       [2.100,4.921,1.309],atol=.001)
        with TemporaryDirectory() as tmp:
            report=Path(tmp)/"fixture.csv"
            header="model,id,status,bounds,span_x,span_y,span_z\n"
            stock=f"phoenix,0x{key('phoenix'):016X},vehicle,measured,2,4,1.25\n"
            comparison=f"deviant,0x{key('deviant'):016X},vehicle,unloaded,,,\n"
            gt=f"phoenix77gt,0x{key('phoenix77gt'):016X},absent,skipped,,,\n"
            report.write_text(header+stock+comparison+gt)
            values=observations(report)
            np.testing.assert_allclose(values["phoenix"],[2,4,1.25])
            self.assertEqual(values["deviant"],"unloaded")
            self.assertEqual(values["phoenix77gt"],"skipped")
            for bad in ("",stock*2,stock.replace("1.25","nan"),
                        stock.replace("vehicle","absent"),stock.replace("phoenix","deviant")):
                report.write_text(header+bad+comparison+gt)
                with self.assertRaises(ValueError):
                    observations(report)

    def test_controls(self):
        self.assertEqual(key("Phoenix"),0x7D409A35DAD5745B)
        self.assertEqual(key("blista2"),0x2C2AED8CDC208C27)
        self.assertEqual(key(CAR["model"]),0xE9B6581308773ED5)
        with self.assertRaises(ValueError):
            check({"dummy":0x08773ED5},CAR["model"])
        self.assertFalse(CAR["traffic"] or CAR["purchasable"])

    def test_mock_reports(self):
        models={n:key(n) for n in ("phoenix","blista2",CAR["model"])}
        entries=[f"{n},0x{k:016X},vehicle\n" for n,k in models.items()]
        with TemporaryDirectory() as tmp:
            a,b=Path(tmp)/"before.csv",Path(tmp)/"after.csv"
            def emit(path, rows):
                path.write_text("model,id,status\n"+''.join(rows))
            emit(a, entries[:-1]+[entries[-1].replace("vehicle","absent")])
            emit(b,entries)
            compare(a,b,models)
            for bad in [entries[:-1],entries+[entries[1]],
                        [entries[0].replace("vehicle","absent")]+entries[1:],
                        [entries[0].replace("vehicle","unknown")]+entries[1:],
                        entries[:-1]+[entries[-1].replace("E9B6","00B6")]]:
                emit(b,bad)
                with self.assertRaises(ValueError):
                    compare(a,b,models)
            with self.assertRaises(ValueError):
                compare(a,a,models)


class GeometryTests(unittest.TestCase):
    def test_exported_geometry(self):
        for preset in CAR["presets"]:
            data,tri,_=load(ROOT/"art"/(preset+".glb"))
            self.assertTrue(np.isfinite(tri).all())
            self.assertTrue((np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)>1e-10).all())
            self.assertAlmostEqual(tri[:,:,2].min(),0,places=5)
            self.assertEqual(data['scenes'][0]['extras']['options'],CAR[preset])
            nodes={n['name']:n for n in data['nodes']}
            for part in ('door_left','door_right','trunk','hood'):
                self.assertEqual(nodes[part]['extras']['motionAxis'],'Y' if 'door' in part else 'X')
            for side,sign in [('left',1),('right',-1)]:
                for end,direction in [('front',1),('rear',-1)]:
                    self.assertEqual(nodes['wheel_'+end+'_'+side]['translation'],
                        [sign*CAR['body']['track']/2,CAR['body']['wheel_radius'],
                         direction*CAR['body']['wheelbase']/2])

    def test_smooth_normals(self):
        # Refined presets carry per-corner normals: unit length, on the face's front side
        # and within the 38 degree smoothing limit of their own face.
        import struct
        for preset in CAR["presets"]:
            path=ROOT/"art"/(preset+".glb")
            raw=path.read_bytes()
            doc,tri,_=load(path)
            jslen=struct.unpack_from('<I',raw,12)[0]
            normals=[]
            for mesh in doc["meshes"]:
                for prim in mesh["primitives"]:
                    acc=doc["accessors"][prim["attributes"]["NORMAL"]]
                    view=doc["bufferViews"][acc["bufferView"]]
                    normals.append(np.frombuffer(raw,'<f4',count=3*acc["count"],
                                   offset=28+jslen+view["byteOffset"]).reshape(-1,3))
            n=np.concatenate(normals)[:,[2,0,1]].reshape(-1,3,3)
            np.testing.assert_allclose(np.linalg.norm(n,axis=2),1,atol=1e-4)
            face=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
            face/=np.linalg.norm(face,axis=1)[:,None]
            self.assertGreater((n*face[:,None]).sum(2).min(),np.cos(np.radians(38))-1e-3)
            smooth=(n*face[:,None]).sum(2)<.9999
            self.assertGreater(smooth.mean(),.2)

    def test_combinations(self):
        slots=CAR['options']
        combinations=list(itertools.product(*slots.values()))
        self.assertEqual(len(combinations),2**len(slots))
        exhausts={}
        for combo in combinations:
            options=dict(zip(slots,combo))
            m=build(options)
            self.assertEqual(len(m.faces),12)
            self.assertEqual('bronze' in m.faces['wheel_rear_left'], options['wheels']=='bronze')
            self.assertEqual('pinstripe' in m.faces['door_left'], options['stripe']=='gold')
            self.assertIn('paint',m.faces['trunk'])
            self.assertIn('upholstery',m.faces['door_left'])
            for material,finish in (('paint',options['paint']),('upholstery',options['interior'])):
                self.assertEqual(m.materials[material]['pbrMetallicRoughness']['baseColorFactor'],
                                 linear(CAR['finish'][finish])+[1])
            exhausts.setdefault(options['exhaust'],len(m.faces['chassis']['bright']))
            self.assertEqual(exhausts[options['exhaust']],len(m.faces['chassis']['bright']))
        self.assertGreater(exhausts['quad'],exhausts['dual'])

    def test_projects(self):
        for preset in CAR["presets"]:
            path=ROOT/"art"/preset
            project=json.loads(path.with_suffix(".vehicle").read_text())
            self.assertEqual(project,project_data(preset))
            data,_,_=load(path.with_suffix(".glb"))
            self.assertNotIn('animations',data)
            materials={m["name"]:m for m in data["materials"]}
            self.assertEqual(materials["glass"]["alphaMode"],"BLEND")
            cfg=project["config"]
            self.assertTrue(cfg["apply_seat_anchors"])
            # The game's own Phoenix wheels and tyres; a tilted wheel like the stock joint.
            self.assertEqual(cfg["wheel_source"],"native")
            np.testing.assert_allclose(cfg["steering_normal"],[0,np.sin(TILT),np.cos(TILT)],atol=1e-12)
            self.assertEqual(cfg["steering_target"],[-HUB[1],HUB[2],-HUB[0]])
            self.assertTrue(project["fit"]["private_handling_info"])
            self.assertEqual(project["fit"]["handling_overrides"],CAR["handling"])
            self.assertEqual(cfg["seat_preview"]["left"]["position"][0],-HUB[1])
            self.assertEqual(cfg["seat_preview"]["right"]["position"][0],HUB[1])
            wheel,=[n for n in data["nodes"] if n["name"]=="steering_wheel"]
            self.assertEqual(wheel["extras"]["motionAxis"],"Z")
            np.testing.assert_allclose(wheel["translation"],HUB[[1,2,0]])
            # Lamps are left to Forge's automatic tail/brake handling.
            lamps={k for k,m in materials.items() if any(m["emissiveFactor"])}
            self.assertEqual(len(lamps),14)
            self.assertEqual(set(cfg["material_overrides"]),set(materials)-lamps)
            # Native game materials name existing, untextured, opaque GT materials.
            native=project["fit"]["native_parts"]
            self.assertEqual(native["paint"],0)
            self.assertTrue(set(native)<=set(materials)-lamps-{"glass"})
            self.assertEqual(native["mirror_caps"],36 if preset=="graphite" else 0)
            self.assertEqual(set(cfg["panels"]),set(PANELS))
            names=[n["name"] for n in data["nodes"]]
            for name in (*HUBS.values(),*PANELS):
                self.assertEqual(names.count(name),1)
            self.assertNotEqual(project["model"],project["template"])
            with zipfile.ZipFile(path.with_suffix(".vadd")) as archive:
                src="assets/"+project["source"]
                self.assertEqual(sorted(archive.namelist()),[src,"vehicle.json"])
                self.assertEqual(json.loads(archive.read("vehicle.json")),dict(project,source=src))
                self.assertEqual(archive.read(src),path.with_suffix(".glb").read_bytes())

    def test_inspection(self):
        path=ROOT/"art"/"inspection.glb"
        doc,shut,_=load(path)
        _,opened,_=load(path,1)
        np.testing.assert_array_equal(shut,load(ROOT/"art"/"club.glb")[1])
        np.testing.assert_array_equal(shut,load(path,3)[1])
        np.testing.assert_array_equal(opened,load(path,2)[1])
        index=0
        for node in doc["nodes"]:
            mesh=doc["meshes"][node["mesh"]]
            count=sum(doc["accessors"][p["attributes"]["POSITION"]]["count"]//3
                      for p in mesh["primitives"])
            a,b=shut[index:index+count],opened[index:index+count]
            index+=count
            name=node["name"]
            if name not in PANELS:
                np.testing.assert_array_equal(a,b)
                continue
            pivot=np.array(node["translation"])[[2,0,1]]
            np.testing.assert_allclose(np.linalg.norm(a-pivot,axis=2),
                                       np.linalg.norm(b-pivot,axis=2),atol=1e-6)
            if name.startswith("door"):
                sign=1 if name.endswith("left") else -1
                self.assertGreater((sign*b[:,:,1]).max(),1.95)
                np.testing.assert_allclose(a[:,:,2],b[:,:,2])
            else:
                self.assertGreater(b[:,:,2].max(),1.45)
                np.testing.assert_allclose(a[:,:,1],b[:,:,1])
                if name=="hood":
                    self.assertLess(abs(b[:,:,1]).max(),.53)
        self.assertEqual(index,len(shut))

    def test_driver_view(self):
        # Cast rays from the proposed eye point into the serialized geometry.
        for preset in CAR["presets"]:
            doc,tri,mat=load(ROOT/"art"/(preset+".glb"))
            a,b,c=tri.transpose(1,0,2)
            ab,ac=b-a,c-a
            def nearest(direction):
                p=np.cross(direction,ac)
                det=(ab*p).sum(1)
                inv=np.divide(1.,det,out=np.zeros_like(det),where=abs(det)>1e-10)
                q=np.cross(EYE-a,ab)
                u=((EYE-a)*p).sum(1)*inv
                v=(q@direction)*inv
                t=(ac*q).sum(1)*inv
                hits=np.flatnonzero((u>=0)&(v>=0)&(u+v<=1)&(t>.001))
                k=hits[np.argmin(t[hits])]
                return doc["materials"][mat[k]]["name"],t[k]
            self.assertGreater(nearest([0,0,1])[1]+EYE[2]-CUSHION[2],.84)
            self.assertEqual(nearest([0,0,-1])[0],"upholstery")
            for yaw in (-.35,0,.35):
                self.assertEqual(nearest([1,yaw,0])[0],"glass")


class StoreTests(unittest.TestCase):
    def test_slot_and_duplicates(self):
        self.assertEqual(palm_slot(155),("cars6.png",(0,216,384,432)))
        self.assertEqual(palm_slot(175),("cars7.png",(0,0,384,216)))
        with self.assertRaises(ValueError):
            panda_rows("0x01\ta\n0x01\tb")
        row='{"Name","Make","muscle",10,"a","Spec",0,0,0,0},\n'
        with self.assertRaises(ValueError):
            palm_rows("local cars={\n"+row*2+"}")

    def test_staged_listing(self):
        info=json.loads((OUT/"listing.json").read_text())
        self.assertEqual(info['model'],CAR['model'])
        self.assertEqual(info['version'],CAR['package_version'])
        self.assertEqual(info['price_proposal'],CAR['listing']['proposed_price'])
        self.assertFalse(info["purchasable"] or info["traffic"])
        self.assertIsNone(info["pandamart"]["spec_item"])
        self.assertIsNone(info["pandamart"]["photo_key"])
        palm=info["palmshift"]
        self.assertIsNone(palm["ratings"])
        self.assertEqual(palm["proposed_row"],palm["installed_rows"]+1)
        self.assertEqual(set(palm["visible_regions"]),{"265x131","548x237","550x266"})
        for rect in palm["visible_regions"].values():
            delta=(np.array(palm["projected_bounds"])-rect)*[384,216,-384,-216]
            self.assertTrue((delta>=3).all())
        for name,size in [("palmshift.png",(384,216)),("pandamart.png",(640,360))]:
            with Image.open(OUT/name) as image:
                self.assertEqual(image.size,size)
                self.assertEqual(image.mode,"RGB")
        with Image.open(OUT/"pandamart.webp") as webp, Image.open(OUT/"pandamart.png") as png:
            np.testing.assert_array_equal(np.asarray(webp),np.asarray(png))


if __name__=='__main__':
    unittest.main()
