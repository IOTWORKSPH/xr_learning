"""Small, self-contained exterior illustration, not a dimensional product replica."""
import json
import struct


def breaker_glb():
    # A shared unit cube with face normals; nodes supply approximate proportions.
    positions, normals = [], []
    faces = [((0, 0, 1), [(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]),
             ((0, 0, -1), [(1,-1,-1),(-1,-1,-1),(-1,1,-1),(1,1,-1)]),
             ((1, 0, 0), [(1,-1,1),(1,-1,-1),(1,1,-1),(1,1,1)]),
             ((-1, 0, 0), [(-1,-1,-1),(-1,-1,1),(-1,1,1),(-1,1,-1)]),
             ((0, 1, 0), [(-1,1,1),(1,1,1),(1,1,-1),(-1,1,-1)]),
             ((0, -1, 0), [(-1,-1,-1),(1,-1,-1),(1,-1,1),(-1,-1,1)])]
    for normal, corners in faces:
        for index in [0,1,2,0,2,3]:
            positions.extend(v / 2 for v in corners[index])
            normals.extend(normal)
    binary = struct.pack('<' + 'f' * (len(positions) + len(normals)), *(positions + normals))
    colors = [[.065,.052,.045,1],[.13,.11,.09,1],[.035,.30,.66,1],[.38,.39,.40,1],[.018,.018,.018,1]]
    materials = [{'pbrMetallicRoughness': {'baseColorFactor': c, 'metallicFactor': .65 if i==3 else 0, 'roughnessFactor': .4 if i==3 else .7}} for i,c in enumerate(colors)]
    nodes = []
    def box(name, material, position, size):
        nodes.append({'name': name, 'mesh': material, 'translation': position, 'scale': size})
    # Approximate exterior only. No invented hidden terminals, circuit, or internals.
    for x in [-.018,.018]:
        box('Illustrative housing',0,[x,.043,0],[.035,.086,.052])
        box('Raised front cover',1,[x,.045,.029],[.032,.065,.012])
        box('Handle recess',4,[x,.068,.036],[.023,.025,.003])
        box('Blue handle segment',2,[x,.068,.042],[.023,.012,.012])
        box('Visible terminal block',1,[x,.009,.032],[.028,.018,.031])
        box('Screw head illustration',3,[x,.009,.049],[.013,.013,.003])
        box('Screw slot illustration',4,[x,.009,.0508],[.009,.002,.0007])
    box('Linked blue handle',2,[0,.068,.049],[.061,.008,.006])
    document = {'asset':{'version':'2.0','generator':'XR Learning exterior illustration', 'extras':{'illustrative':True,'dimensionsVerified':False,'internalMechanismIncluded':False,'note':'Approximate exterior inspired by user reference photos. Not an installation or engineering reference.'}},
        'scene':0,'scenes':[{'nodes':list(range(len(nodes)))}], 'nodes':nodes,
        'materials':materials,'meshes':[{'primitives':[{'attributes':{'POSITION':0,'NORMAL':1},'material':i}]} for i in range(len(colors))],
        'buffers':[{'byteLength':len(binary)}], 'bufferViews':[{'buffer':0,'byteOffset':0,'byteLength':len(positions)*4},{'buffer':0,'byteOffset':len(positions)*4,'byteLength':len(normals)*4}],
        'accessors':[{'bufferView':0,'componentType':5126,'count':36,'type':'VEC3','min':[-.5,-.5,-.5],'max':[.5,.5,.5]},{'bufferView':1,'componentType':5126,'count':36,'type':'VEC3'}]}
    encoded=json.dumps(document,separators=(',',':')).encode()
    encoded+=b' '*((-len(encoded))%4)
    return struct.pack('<4sII',b'glTF',2,12+8+len(encoded)+8+len(binary))+struct.pack('<I4s',len(encoded),b'JSON')+encoded+struct.pack('<I4s',len(binary),b'BIN\0')+binary
