{
  "format": "solidcraft/100",
  "name": "Untitled",
  "units": "mm",
  "params": [],
  "features": [
    {
      "id": 1,
      "name": "Sleeve",
      "suppressed": false,
      "body_names": [
        "Sleeve"
      ],
      "requested_body_names": [
        "Sleeve"
      ],
      "param_names": [
        "d1",
        "d2",
        "d3"
      ],
      "type": "box",
      "corner": [-38.099999999999994, -59.8, -33.3],
      "length": "76.19999999999999",
      "width": "121.89999999999999",
      "height": "36.5",
      "operation": "new_body"
    },
    {
      "id": 2,
      "name": "EndCorners",
      "suppressed": false,
      "param_names": [
        "d4"
      ],
      "edge_refs": [
        {
          "dir": [0.0, 0.0, 1.0],
          "min": [-38.099999999999994, -59.8, -33.3],
          "max": [38.099999999999994, 62.099999999999994, 3.200000000000003]
        },
        {
          "dir": [0.0, 0.0, 1.0],
          "min": [-38.099999999999994, -59.8, -33.3],
          "max": [38.099999999999994, 62.099999999999994, 3.200000000000003]
        }
      ],
      "edge_names": [
        "F1:+y|F1:-x",
        "F1:+x|F1:+y"
      ],
      "type": "chamfer",
      "edges": [
        [-38.099999999999994, 62.099999999999994, -15.35],
        [38.099999999999994, 62.099999999999994, -15.35]
      ],
      "distance": "4.5",
      "body": "Sleeve",
      "measure": "exact"
    },
    {
      "id": 3,
      "name": "FrontEdge",
      "suppressed": false,
      "param_names": [
        "d5"
      ],
      "edge_refs": [
        {
          "dir": [0.0, -1.0, 0.0],
          "min": [-38.099999999999994, -59.8, -33.3],
          "max": [38.10000000000001, 62.10000000000001, 3.200000000000003]
        },
        {
          "dir": [0.0, 1.0, 0.0],
          "min": [-38.099999999999994, -59.8, -33.3],
          "max": [38.10000000000001, 62.10000000000001, 3.200000000000003]
        },
        {
          "dir": [-1.0, 0.0, 0.0],
          "min": [-38.099999999999994, -59.8, -33.3],
          "max": [38.10000000000001, 62.10000000000001, 3.200000000000003]
        }
      ],
      "edge_names": [
        "F1:+z|F1:-x",
        "F1:+x|F1:+z",
        "F1:+y|F1:+z"
      ],
      "type": "chamfer",
      "edges": [
        [-38.099999999999994, 0.0, 3.2],
        [38.099999999999994, 0.0, 3.2],
        [0.0, 62.099999999999994, 3.2]
      ],
      "distance": "1.6",
      "body": "Sleeve",
      "measure": "exact"
    },
    {
      "id": 4,
      "name": "BackEdge",
      "suppressed": false,
      "param_names": [
        "d6"
      ],
      "edge_refs": [
        {
          "dir": [0.0, -1.0, 0.0],
          "min": [-38.099999999999994, -59.80000000000001, -33.3],
          "max": [38.099999999999994, 62.099999999999994, 3.200000000000013]
        },
        {
          "dir": [0.0, 1.0, 0.0],
          "min": [-38.099999999999994, -59.80000000000001, -33.3],
          "max": [38.099999999999994, 62.099999999999994, 3.200000000000013]
        },
        {
          "dir": [-1.0, 0.0, 0.0],
          "min": [-38.099999999999994, -59.80000000000001, -33.3],
          "max": [38.099999999999994, 62.099999999999994, 3.200000000000013]
        }
      ],
      "edge_names": [
        "F1:-x|F1:-z",
        "F1:+x|F1:-z",
        "F1:+y|F1:-z"
      ],
      "type": "chamfer",
      "edges": [
        [-38.099999999999994, 0.0, -33.3],
        [38.099999999999994, 0.0, -33.3],
        [0.0, 62.099999999999994, -33.3]
      ],
      "distance": "2.8",
      "body": "Sleeve",
      "measure": "exact"
    },
    {
      "id": 5,
      "name": "Room",
      "suppressed": false,
      "body_names": [
        "Room"
      ],
      "requested_body_names": [
        "Room"
      ],
      "param_names": [
        "d7",
        "d8",
        "d9"
      ],
      "type": "box",
      "corner": [-36.3, -64.8, -31.5],
      "length": "72.6",
      "width": "124.89999999999999",
      "height": "32.3",
      "operation": "new_body"
    },
    {
      "id": 6,
      "name": "RoomCorners",
      "suppressed": false,
      "param_names": [
        "d10"
      ],
      "edge_refs": [
        {
          "dir": [0.0, 0.0, 1.0],
          "min": [-36.3, -64.8, -31.5],
          "max": [36.3, 60.099999999999994, 0.7999999999999972]
        },
        {
          "dir": [0.0, 0.0, 1.0],
          "min": [-36.3, -64.8, -31.5],
          "max": [36.3, 60.099999999999994, 0.7999999999999972]
        }
      ],
      "edge_names": [
        "F5:+y|F5:-x",
        "F5:+x|F5:+y"
      ],
      "type": "fillet",
      "edges": [
        [-36.3, 60.099999999999994, -15.35],
        [36.3, 60.099999999999994, -15.35]
      ],
      "radius": "6",
      "body": "Room",
      "turn": "auto",
      "overflow": "keep_edges"
    },
    {
      "id": 7,
      "name": "RoomBack",
      "suppressed": false,
      "param_names": [
        "d11"
      ],
      "edge_refs": [
        {
          "dir": [0.0, -1.0, 0.0],
          "min": [-36.3, -64.8, -31.5],
          "max": [36.3, 60.099999999999994, 0.7999999999999972]
        },
        {
          "dir": [0.0, 1.0, 0.0],
          "min": [-36.3, -64.8, -31.5],
          "max": [36.3, 60.099999999999994, 0.7999999999999972]
        }
      ],
      "edge_names": [
        "F5:-x|F5:-z",
        "F5:+x|F5:-z"
      ],
      "type": "chamfer",
      "edges": [
        [-36.3, 0.0, -31.5],
        [36.3, 0.0, -31.5]
      ],
      "distance": "2.2",
      "body": "Room",
      "measure": "exact"
    },
    {
      "id": 8,
      "name": "Room_cut",
      "suppressed": false,
      "name_kept_by": [],
      "type": "combine",
      "target": "Sleeve",
      "tools": [
        "Room"
      ],
      "operation": "cut",
      "keep_tools": false
    },
    {
      "id": 9,
      "name": "Relief",
      "suppressed": false,
      "body_names": [
        "Relief"
      ],
      "requested_body_names": [
        "Relief"
      ],
      "param_names": [
        "d12",
        "d13",
        "d14"
      ],
      "type": "box",
      "corner": [-33.6, -64.8, -1.0],
      "length": "67.2",
      "width": "122.19999999999999",
      "height": "2.4",
      "operation": "new_body"
    },
    {
      "id": 10,
      "name": "Relief_cut",
      "suppressed": false,
      "name_kept_by": [],
      "type": "combine",
      "target": "Sleeve",
      "tools": [
        "Relief"
      ],
      "operation": "cut",
      "keep_tools": false
    },
    {
      "id": 11,
      "name": "GripA",
      "suppressed": false,
      "body_names": [
        "GripA"
      ],
      "requested_body_names": [
        "GripA"
      ],
      "param_names": [
        "d15",
        "d16",
        "d17"
      ],
      "type": "box",
      "corner": [-40.099999999999994, -64.8, -26.35],
      "length": "6.799999999999997",
      "width": "34.8",
      "height": "22",
      "operation": "new_body"
    },
    {
      "id": 12,
      "name": "GripA_r",
      "suppressed": false,
      "param_names": [
        "d18"
      ],
      "edge_refs": [
        {
          "dir": [-1.0, 0.0, 0.0],
          "min": [-40.099999999999994, -64.8, -26.35],
          "max": [-33.3, -30.0, -4.350000000000001]
        },
        {
          "dir": [-1.0, 0.0, 0.0],
          "min": [-40.099999999999994, -64.8, -26.35],
          "max": [-33.3, -30.0, -4.350000000000001]
        }
      ],
      "edge_names": [
        "F11:+y|F11:-z",
        "F11:+y|F11:+z"
      ],
      "type": "fillet",
      "edges": [
        [-36.699999999999996, -30.0, -26.35],
        [-36.70000000057394, -30.0, -4.350000000000001]
      ],
      "radius": "8",
      "body": "GripA",
      "turn": "auto",
      "overflow": "keep_edges"
    },
    {
      "id": 13,
      "name": "GripA_cut",
      "suppressed": false,
      "name_kept_by": [],
      "type": "combine",
      "target": "Sleeve",
      "tools": [
        "GripA"
      ],
      "operation": "cut",
      "keep_tools": false
    },
    {
      "id": 14,
      "name": "GripB",
      "suppressed": false,
      "body_names": [
        "GripB"
      ],
      "requested_body_names": [
        "GripB"
      ],
      "param_names": [
        "d19",
        "d20",
        "d21"
      ],
      "type": "box",
      "corner": [33.3, -64.8, -26.35],
      "length": "6.799999999999997",
      "width": "34.8",
      "height": "22",
      "operation": "new_body"
    },
    {
      "id": 15,
      "name": "GripB_r",
      "suppressed": false,
      "param_names": [
        "d22"
      ],
      "edge_refs": [
        {
          "dir": [-1.0, 0.0, 0.0],
          "min": [33.3, -64.8, -26.35],
          "max": [40.099999999999994, -30.0, -4.350000000000001]
        },
        {
          "dir": [-1.0, 0.0, 0.0],
          "min": [33.3, -64.8, -26.35],
          "max": [40.099999999999994, -30.0, -4.350000000000001]
        }
      ],
      "edge_names": [
        "F14:+y|F14:-z",
        "F14:+y|F14:+z"
      ],
      "type": "fillet",
      "edges": [
        [36.699999999999996, -30.0, -26.35],
        [36.699999999426055, -30.0, -4.350000000000001]
      ],
      "radius": "8",
      "body": "GripB",
      "turn": "auto",
      "overflow": "keep_edges"
    },
    {
      "id": 16,
      "name": "GripB_cut",
      "suppressed": false,
      "name_kept_by": [],
      "type": "combine",
      "target": "Sleeve",
      "tools": [
        "GripB"
      ],
      "operation": "cut",
      "keep_tools": false
    },
    {
      "id": 17,
      "name": "Mouth",
      "suppressed": false,
      "param_names": [
        "d23"
      ],
      "edge_refs": [
        {
          "dir": [1.0, 0.0, 0.0],
          "min": [-38.099999999999994, -59.80000000000001, -33.300000000000004],
          "max": [38.099999999999994, 62.099999999999994, 3.200000000000013]
        },
        {
          "dir": [-1.0, 0.0, 0.0],
          "min": [-38.099999999999994, -59.80000000000001, -33.300000000000004],
          "max": [38.099999999999994, 62.099999999999994, 3.200000000000013]
        }
      ],
      "edge_names": [
        "F1:-y#[F11:-z,F14:-z,F1:-z,F4:blend(F1:+x|F1:-z),F4:blend(F1:-x|F1:-z),F5:-z,F7:blend(F5:+x|F5:-z),F7:blend(F5:-x|F5:-z)]|F5:-z",
        "F1:-y#[F11:+z,F14:+z,F1:+z,F3:blend(F1:+x|F1:+z),F3:blend(F1:+z|F1:-x),F5:+z,F9:+x,F9:+z,F9:-x]|F9:+z"
      ],
      "type": "chamfer",
      "edges": [
        [0.0, -59.8, -31.5],
        [0.0, -59.8, 1.4]
      ],
      "distance": "0.9",
      "body": "Sleeve",
      "measure": "exact"
    },
    {
      "id": 18,
      "name": "SlitTop",
      "suppressed": false,
      "param_names": [
        "d24",
        "d25",
        "d26"
      ],
      "participants": [
        "Sleeve"
      ],
      "name_kept_by": [],
      "type": "box",
      "corner": [-39.099999999999994, 11.5, -16.9],
      "length": "3.299999999999997",
      "width": "1",
      "height": "13.999999999999998",
      "operation": "cut"
    },
    {
      "id": 19,
      "name": "SlitA",
      "suppressed": false,
      "param_names": [
        "d27",
        "d28",
        "d29"
      ],
      "participants": [
        "Sleeve"
      ],
      "name_kept_by": [],
      "type": "box",
      "corner": [-39.099999999999994, 11.5, -3.9000000000000004],
      "length": "3.299999999999997",
      "width": "29.5",
      "height": "1",
      "operation": "cut"
    },
    {
      "id": 20,
      "name": "SlitB",
      "suppressed": false,
      "param_names": [
        "d30",
        "d31",
        "d32"
      ],
      "participants": [
        "Sleeve"
      ],
      "name_kept_by": [],
      "type": "box",
      "corner": [-39.099999999999994, 11.5, -16.9],
      "length": "3.299999999999997",
      "width": "29.5",
      "height": "0.9999999999999982",
      "operation": "cut"
    },
    {
      "id": 21,
      "name": "BumpS",
      "suppressed": false,
      "type": "sketch",
      "plane": {
        "type": "custom",
        "plane": {
          "origin": [0.0, 0.0, -13.9],
          "x_dir": [1.0, 0.0, 0.0],
          "y_dir": [0.0, 1.0, 0.0]
        }
      },
      "sketch": {
        "points": [
          {
            "id": "origin",
            "pos": [0.0, 0.0],
            "fixed": true
          },
          {
            "id": "l1.start",
            "pos": [-36.599999999999994, 14.8],
            "fixed": false
          },
          {
            "id": "l1.end",
            "pos": [-36.3, 14.8],
            "fixed": false
          },
          {
            "id": "l2.end",
            "pos": [-35.3, 15.8],
            "fixed": false
          },
          {
            "id": "l3.end",
            "pos": [-35.3, 16.2],
            "fixed": false
          },
          {
            "id": "l4.end",
            "pos": [-36.3, 17.2],
            "fixed": false
          },
          {
            "id": "l5.end",
            "pos": [-36.599999999999994, 17.2],
            "fixed": false
          }
        ],
        "curves": [
          {
            "id": "l1",
            "type": "line",
            "a": 1,
            "b": 2,
            "construction": false
          },
          {
            "id": "l2",
            "type": "line",
            "a": 2,
            "b": 3,
            "construction": false
          },
          {
            "id": "l3",
            "type": "line",
            "a": 3,
            "b": 4,
            "construction": false
          },
          {
            "id": "l4",
            "type": "line",
            "a": 4,
            "b": 5,
            "construction": false
          },
          {
            "id": "l5",
            "type": "line",
            "a": 5,
            "b": 6,
            "construction": false
          },
          {
            "id": "l6",
            "type": "line",
            "a": 6,
            "b": 1,
            "construction": false
          }
        ],
        "constraints": [],
        "counters": {
          "l": 6
        }
      }
    },
    {
      "id": 22,
      "name": "Bump",
      "suppressed": false,
      "param_names": [
        "d33"
      ],
      "name_kept_by": [],
      "type": "extrude",
      "sketch": 21,
      "profiles": {
        "type": "all"
      },
      "extent": {
        "distance": "8",
        "convention": "total_distance",
        "direction": "positive"
      },
      "operation": "join",
      "targets": [
        "Sleeve"
      ]
    },
    {
      "id": 23,
      "name": "GhostS",
      "suppressed": false,
      "type": "sketch",
      "plane": {
        "type": "custom",
        "plane": {
          "origin": [0.0, 6.0, 2.6],
          "x_dir": [-1.0, 0.0, 0.0],
          "y_dir": [0.0, -1.0, 0.0]
        }
      },
      "sketch": {
        "points": [
          {
            "id": "origin",
            "pos": [0.0, 0.0],
            "fixed": true
          },
          {
            "id": "p1",
            "pos": [13.834904914102072, 4.284842997218116],
            "fixed": false
          },
          {
            "id": "p2",
            "pos": [16.43447446723536, 3.85159534075108],
            "fixed": false
          },
          {
            "id": "p3",
            "pos": [19.903214991897144, 2.8474708388669447],
            "fixed": false
          },
          {
            "id": "p4",
            "pos": [21.194220263700885, 0.2662128242391534],
            "fixed": false
          },
          {
            "id": "p5",
            "pos": [22.491496610335265, -2.328339869029622],
            "fixed": false
          },
          {
            "id": "p6",
            "pos": [20.179978427756634, -5.219347173126125],
            "fixed": false
          },
          {
            "id": "p7",
            "pos": [17.451642804767268, -5.033347093648963],
            "fixed": false
          },
          {
            "id": "p8",
            "pos": [15.936969197336902, -4.930041587605339],
            "fixed": false
          },
          {
            "id": "p9",
            "pos": [14.98669232466531, -3.4976444819531567],
            "fixed": false
          },
          {
            "id": "p10",
            "pos": [14.010913081015724, -2.521698009641415],
            "fixed": false
          },
          {
            "id": "p11",
            "pos": [13.343252647378883, -9.99878414455989],
            "fixed": false
          },
          {
            "id": "p12",
            "pos": [10.68598920580358, -17.768813088400936],
            "fixed": false
          },
          {
            "id": "p13",
            "pos": [3.6125930613169936, -21.459549662067825],
            "fixed": false
          },
          {
            "id": "p14",
            "pos": [1.5663413440749678, -22.526886598244946],
            "fixed": false
          },
          {
            "id": "p15",
            "pos": [-1.307148757661244, -23.474236969328903],
            "fixed": false
          },
          {
            "id": "p16",
            "pos": [-3.6209663343444585, -22.740521214142518],
            "fixed": false
          },
          {
            "id": "p17",
            "pos": [-5.976382040737674, -21.99342716598407],
            "fixed": false
          },
          {
            "id": "p18",
            "pos": [-6.33492029238886, -19.08072194297351],
            "fixed": false
          },
          {
            "id": "p19",
            "pos": [-8.292624433022072, -17.817309400424648],
            "fixed": false
          },
          {
            "id": "p20",
            "pos": [-9.64533708115943, -16.94479385565315],
            "fixed": false
          },
          {
            "id": "p21",
            "pos": [-11.30110987227947, -17.055582844328015],
            "fixed": false
          },
          {
            "id": "p22",
            "pos": [-12.838693806424477, -16.988691379467724],
            "fixed": false
          },
          {
            "id": "p23",
            "pos": [-13.555310430905948, -16.95733600531446],
            "fixed": false
          },
          {
            "id": "p24",
            "pos": [-14.291158351534754, -16.911766194878382],
            "fixed": false
          },
          {
            "id": "p25",
            "pos": [-14.923324501630098, -16.536755920005337],
            "fixed": false
          },
          {
            "id": "p26",
            "pos": [-16.995287625677804, -15.30637103823125],
            "fixed": false
          },
          {
            "id": "p27",
            "pos": [-15.791951980006596, -12.516996953556852],
            "fixed": false
          },
          {
            "id": "p28",
            "pos": [-16.88240827872605, -10.78534415698591],
            "fixed": false
          },
          {
            "id": "p29",
            "pos": [-17.278531172195624, -10.155895472650514],
            "fixed": false
          },
          {
            "id": "p30",
            "pos": [-18.030725694549666, -9.863119892390106],
            "fixed": false
          },
          {
            "id": "p31",
            "pos": [-18.615440711759735, -9.453827741776156],
            "fixed": false
          },
          {
            "id": "p32",
            "pos": [-19.67613030861636, -8.711332481826862],
            "fixed": false
          },
          {
            "id": "p33",
            "pos": [-21.72397069814882, -7.02692178231351],
            "fixed": false
          },
          {
            "id": "p34",
            "pos": [-21.554066377403664, -5.611038507048705],
            "fixed": false
          },
          {
            "id": "p35",
            "pos": [-21.455317852403653, -4.788148067770438],
            "fixed": false
          },
          {
            "id": "p36",
            "pos": [-20.12233818640008, -4.752361134070178],
            "fixed": false
          },
          {
            "id": "p37",
            "pos": [-19.594982600307716, -4.6817070243114935],
            "fixed": false
          },
          {
            "id": "p38",
            "pos": [-18.98463979062304, -4.599974015685315],
            "fixed": false
          },
          {
            "id": "p39",
            "pos": [-18.371412286516264, -4.540398804794108],
            "fixed": false
          },
          {
            "id": "p40",
            "pos": [-17.761529355652506, -4.4556556802492215],
            "fixed": false
          },
          {
            "id": "p41",
            "pos": [-16.25810187575179, -4.246870695554022],
            "fixed": false
          },
          {
            "id": "p42",
            "pos": [-14.466372182303195, -3.7965239083820697],
            "fixed": false
          },
          {
            "id": "p43",
            "pos": [-13.466553818469443, -2.546782308964028],
            "fixed": false
          },
          {
            "id": "p44",
            "pos": [-16.088448397999862, -4.8773645590278605],
            "fixed": false
          },
          {
            "id": "p45",
            "pos": [-19.891771668459743, -2.391970374977978],
            "fixed": false
          },
          {
            "id": "p46",
            "pos": [-19.368931256245446, 0.9192407499378061],
            "fixed": false
          },
          {
            "id": "p47",
            "pos": [-18.98012461674497, 3.3817246072730316],
            "fixed": false
          },
          {
            "id": "p48",
            "pos": [-16.084978403260234, 4.62239405176939],
            "fixed": false
          },
          {
            "id": "p49",
            "pos": [-13.994034826058423, 5.214174479955329],
            "fixed": false
          },
          {
            "id": "p50",
            "pos": [-12.752194780927006, 5.565605513465114],
            "fixed": false
          },
          {
            "id": "p51",
            "pos": [-11.418797043268059, 5.8278618628830205],
            "fixed": false
          },
          {
            "id": "p52",
            "pos": [-10.126119484842816, 5.666235360914327],
            "fixed": false
          },
          {
            "id": "p53",
            "pos": [-10.126119484842816, 7.492957651917967],
            "fixed": false
          },
          {
            "id": "p54",
            "pos": [-10.555311846252694, 9.254795222007116],
            "fixed": false
          },
          {
            "id": "p55",
            "pos": [-10.70376909107702, 11.0662578975895],
            "fixed": false
          },
          {
            "id": "p56",
            "pos": [-10.851933685742578, 12.873581663783655],
            "fixed": false
          },
          {
            "id": "p57",
            "pos": [-10.570905918998251, 14.724844760957915],
            "fixed": false
          },
          {
            "id": "p58",
            "pos": [-9.925194247268697, 16.416070028453912],
            "fixed": false
          },
          {
            "id": "p59",
            "pos": [-7.001744582714951, 24.072759746522287],
            "fixed": false
          },
          {
            "id": "p60",
            "pos": [3.161786395324132, 25.042895022824286],
            "fixed": false
          },
          {
            "id": "p61",
            "pos": [8.510260696891342, 19.379779993420453],
            "fixed": false
          },
          {
            "id": "p62",
            "pos": [10.460648583555459, 17.31463143735539],
            "fixed": false
          },
          {
            "id": "p63",
            "pos": [11.472381989567449, 14.705864307803806],
            "fixed": false
          },
          {
            "id": "p64",
            "pos": [12.277587997823275, 12.020715486814865],
            "fixed": false
          },
          {
            "id": "p65",
            "pos": [13.038060338953775, 9.48615607609267],
            "fixed": false
          },
          {
            "id": "p66",
            "pos": [13.501283733111336, 6.905525168947942],
            "fixed": false
          },
          {
            "id": "p67",
            "pos": [0.2972012198474474, 12.045799786137476],
            "fixed": false
          },
          {
            "id": "p68",
            "pos": [0.07892600857519334, 12.373191699463092],
            "fixed": false
          },
          {
            "id": "p69",
            "pos": [0.03820582934148306, 12.742265356829783],
            "fixed": false
          },
          {
            "id": "p70",
            "pos": [-0.255364087064148, 13.050467781173602],
            "fixed": false
          },
          {
            "id": "p71",
            "pos": [-1.1150030248500389, 13.953042677966698],
            "fixed": false
          },
          {
            "id": "p72",
            "pos": [-2.2478517894247085, 13.09081169591747],
            "fixed": false
          },
          {
            "id": "p73",
            "pos": [-2.3400365894353046, 12.045799786137476],
            "fixed": false
          },
          {
            "id": "p74",
            "pos": [-2.4230238130276103, 11.105389404532772],
            "fixed": false
          },
          {
            "id": "p75",
            "pos": [-1.8748900656630116, 9.68775022831539],
            "fixed": false
          },
          {
            "id": "p76",
            "pos": [-0.7074667751886808, 9.860706472144793],
            "fixed": false
          },
          {
            "id": "p77",
            "pos": [-0.5411578706797614, 9.88533089264649],
            "fixed": false
          },
          {
            "id": "p78",
            "pos": [-0.25051445586177046, 10.01618732077945],
            "fixed": false
          },
          {
            "id": "p79",
            "pos": [-0.1297753617889389, 10.136968222017824],
            "fixed": false
          },
          {
            "id": "p80",
            "pos": [0.13707977583811082, 10.403823359644871],
            "fixed": false
          },
          {
            "id": "p81",
            "pos": [0.23507577185844813, 10.842882212121646],
            "fixed": false
          },
          {
            "id": "p82",
            "pos": [0.3223273263355939, 11.191846622864707],
            "fixed": false
          },
          {
            "id": "p83",
            "pos": [0.46815071973104333, 9.004537529098528],
            "fixed": false
          },
          {
            "id": "p84",
            "pos": [-1.3997516293272159, 6.573868924737482],
            "fixed": false
          },
          {
            "id": "p85",
            "pos": [-3.696302846643364, 7.951833100859604],
            "fixed": false
          },
          {
            "id": "p86",
            "pos": [-5.005786885614758, 8.73751516280933],
            "fixed": false
          },
          {
            "id": "p87",
            "pos": [-5.747947688239755, 10.437519935068245],
            "fixed": false
          },
          {
            "id": "p88",
            "pos": [-5.806059648337139, 11.92021106086227],
            "fixed": false
          },
          {
            "id": "p89",
            "pos": [-5.859238362901071, 13.275473946097426],
            "fixed": false
          },
          {
            "id": "p90",
            "pos": [-5.513618525401028, 14.956790915360994],
            "fixed": false
          },
          {
            "id": "p91",
            "pos": [-4.223742047066813, 15.687663783290818],
            "fixed": false
          },
          {
            "id": "p92",
            "pos": [-2.012519254613073, 16.94074995595187],
            "fixed": false
          },
          {
            "id": "p93",
            "pos": [0.2972012198474474, 14.096357641429886],
            "fixed": false
          },
          {
            "id": "p94",
            "pos": [8.460008483915043, 12.44765026128571],
            "fixed": false
          },
          {
            "id": "p95",
            "pos": [8.331744100045425, 12.832485220060107],
            "fixed": false
          },
          {
            "id": "p96",
            "pos": [8.195243704564877, 13.269746364418763],
            "fixed": false
          },
          {
            "id": "p97",
            "pos": [7.882317070515302, 13.552780875108898],
            "fixed": false
          },
          {
            "id": "p98",
            "pos": [6.697669227839438, 14.62463298516408],
            "fixed": false
          },
          {
            "id": "p99",
            "pos": [5.728746359338036, 13.237220389630444],
            "fixed": false
          },
          {
            "id": "p100",
            "pos": [5.8228124817978255, 12.045799786137476],
            "fixed": false
          },
          {
            "id": "p101",
            "pos": [5.899821280718244, 11.070229578315582],
            "fixed": false
          },
          {
            "id": "p102",
            "pos": [6.9186200977061025, 9.714046935438594],
            "fixed": false
          },
          {
            "id": "p103",
            "pos": [7.9576953899797465, 10.589070910142354],
            "fixed": false
          },
          {
            "id": "p104",
            "pos": [8.292069099950162, 10.870683977204209],
            "fixed": false
          },
          {
            "id": "p105",
            "pos": [8.380073183406985, 11.294859478749567],
            "fixed": false
          },
          {
            "id": "p106",
            "pos": [8.485176397568729, 11.694201523965543],
            "fixed": false
          },
          {
            "id": "p107",
            "pos": [8.626986303072558, 9.708152125097781],
            "fixed": false
          },
          {
            "id": "p108",
            "pos": [6.908502763645988, 7.208083625944178],
            "fixed": false
          },
          {
            "id": "p109",
            "pos": [4.717681867974645, 8.30347317019708],
            "fixed": false
          },
          {
            "id": "p110",
            "pos": [3.2410527811835856, 9.041787713592607],
            "fixed": false
          },
          {
            "id": "p111",
            "pos": [2.4404455611369027, 10.782010979098773],
            "fixed": false
          },
          {
            "id": "p112",
            "pos": [2.3567476157304523, 12.372313748986802],
            "fixed": false
          },
          {
            "id": "p113",
            "pos": [2.3161110508278258, 13.144492096467857],
            "fixed": false
          },
          {
            "id": "p114",
            "pos": [2.3906114198159854, 13.912447920229603],
            "fixed": false
          },
          {
            "id": "p115",
            "pos": [2.6832615785797813, 14.632785382443933],
            "fixed": false
          },
          {
            "id": "p116",
            "pos": [2.843675672747887, 15.027654060947372],
            "fixed": false
          },
          {
            "id": "p117",
            "pos": [3.0570176384866903, 15.366542944795853],
            "fixed": false
          },
          {
            "id": "p118",
            "pos": [3.336289504278434, 15.687663783290818],
            "fixed": false
          },
          {
            "id": "p119",
            "pos": [5.442952575722417, 18.110347219034164],
            "fixed": false
          },
          {
            "id": "p120",
            "pos": [8.460008483915043, 14.758290493388063],
            "fixed": false
          },
          {
            "id": "p121",
            "pos": [6.852564776156567, 13.92954705093452],
            "fixed": false
          },
          {
            "id": "p122",
            "pos": [8.179984089143627, 14.14217829485919],
            "fixed": false
          },
          {
            "id": "p123",
            "pos": [8.81160674608698, 12.366335324314912],
            "fixed": false
          },
          {
            "id": "p124",
            "pos": [8.384671971616132, 11.216972729352857],
            "fixed": false
          },
          {
            "id": "p125",
            "pos": [8.232828346383258, 10.80814045755983],
            "fixed": false
          },
          {
            "id": "p126",
            "pos": [7.906314383533928, 10.356037769435298],
            "fixed": false
          },
          {
            "id": "p127",
            "pos": [7.430256189556308, 10.312809160269328],
            "fixed": false
          },
          {
            "id": "p128",
            "pos": [5.597722702542928, 10.146207605601651],
            "fixed": false
          },
          {
            "id": "p129",
            "pos": [5.091270699219403, 13.647432297886217],
            "fixed": false
          },
          {
            "id": "p130",
            "pos": [-1.2349059756121192, 13.452360063487374],
            "fixed": false
          },
          {
            "id": "p131",
            "pos": [0.09477092431397095, 13.622097155570378],
            "fixed": false
          },
          {
            "id": "p132",
            "pos": [0.6187819371633259, 11.806244727606536],
            "fixed": false
          },
          {
            "id": "p133",
            "pos": [0.2218229003830027, 10.714659635417565],
            "fixed": false
          },
          {
            "id": "p134",
            "pos": [0.08105817401761073, 10.327525282538593],
            "fixed": false
          },
          {
            "id": "p135",
            "pos": [-0.2556149300573723, 9.876635002214654],
            "fixed": false
          },
          {
            "id": "p136",
            "pos": [-0.7074667751886808, 9.835580365656647],
            "fixed": false
          },
          {
            "id": "p137",
            "pos": [-2.5764979177164546, 9.665676044911493],
            "fixed": false
          },
          {
            "id": "p138",
            "pos": [-3.0744212592702946, 13.217487407496657],
            "fixed": false
          }
        ],
        "curves": [
          {
            "id": "s1",
            "type": "spline",
            "pts": [1, 2, 3, 4],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s2",
            "type": "spline",
            "pts": [4, 5, 6, 7],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s3",
            "type": "spline",
            "pts": [7, 8, 9, 10],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s4",
            "type": "spline",
            "pts": [10, 11, 12, 13],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s5",
            "type": "spline",
            "pts": [13, 14, 15, 16],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s6",
            "type": "spline",
            "pts": [16, 17, 18, 19],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s7",
            "type": "spline",
            "pts": [19, 20, 21, 22],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s8",
            "type": "spline",
            "pts": [22, 23, 24, 25],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s9",
            "type": "spline",
            "pts": [25, 26, 27, 28],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s10",
            "type": "spline",
            "pts": [28, 29, 30, 31],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s11",
            "type": "spline",
            "pts": [31, 32, 33, 34],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s12",
            "type": "spline",
            "pts": [34, 35, 36, 37],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s13",
            "type": "spline",
            "pts": [37, 38, 39, 40],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s14",
            "type": "spline",
            "pts": [40, 41, 42, 43],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s15",
            "type": "spline",
            "pts": [43, 44, 45, 46],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s16",
            "type": "spline",
            "pts": [46, 47, 48, 49],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s17",
            "type": "spline",
            "pts": [49, 50, 51, 52],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s18",
            "type": "spline",
            "pts": [52, 53, 54, 55],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s19",
            "type": "spline",
            "pts": [55, 56, 57, 58],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s20",
            "type": "spline",
            "pts": [58, 59, 60, 61],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s21",
            "type": "spline",
            "pts": [61, 62, 63, 64],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s22",
            "type": "spline",
            "pts": [64, 65, 66, 1],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s23",
            "type": "spline",
            "pts": [67, 68, 69, 70],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s24",
            "type": "spline",
            "pts": [70, 71, 72, 73],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s25",
            "type": "spline",
            "pts": [73, 74, 75, 76],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s26",
            "type": "spline",
            "pts": [76, 77, 78, 79],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s27",
            "type": "spline",
            "pts": [79, 80, 81, 82],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s28",
            "type": "spline",
            "pts": [82, 83, 84, 85],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s29",
            "type": "spline",
            "pts": [85, 86, 87, 88],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s30",
            "type": "spline",
            "pts": [88, 89, 90, 91],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s31",
            "type": "spline",
            "pts": [91, 92, 93, 67],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s32",
            "type": "spline",
            "pts": [94, 95, 96, 97],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s33",
            "type": "spline",
            "pts": [97, 98, 99, 100],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s34",
            "type": "spline",
            "pts": [100, 101, 102, 103],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s35",
            "type": "spline",
            "pts": [103, 104, 105, 106],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s36",
            "type": "spline",
            "pts": [106, 107, 108, 109],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s37",
            "type": "spline",
            "pts": [109, 110, 111, 112],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s38",
            "type": "spline",
            "pts": [112, 113, 114, 115],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s39",
            "type": "spline",
            "pts": [115, 116, 117, 118],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s40",
            "type": "spline",
            "pts": [118, 119, 120, 94],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s41",
            "type": "spline",
            "pts": [121, 122, 123, 124],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s42",
            "type": "spline",
            "pts": [124, 125, 126, 127],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s43",
            "type": "spline",
            "pts": [127, 128, 129, 121],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s44",
            "type": "spline",
            "pts": [130, 131, 132, 133],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s45",
            "type": "spline",
            "pts": [133, 134, 135, 136],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s46",
            "type": "spline",
            "pts": [136, 137, 138, 130],
            "control": true,
            "degree": 3,
            "construction": false
          }
        ],
        "constraints": [
          {
            "id": "k1",
            "type": "fix",
            "p": 1
          },
          {
            "id": "k2",
            "type": "fix",
            "p": 2
          },
          {
            "id": "k3",
            "type": "fix",
            "p": 3
          },
          {
            "id": "k4",
            "type": "fix",
            "p": 4
          },
          {
            "id": "k5",
            "type": "fix",
            "p": 5
          },
          {
            "id": "k6",
            "type": "fix",
            "p": 6
          },
          {
            "id": "k7",
            "type": "fix",
            "p": 7
          },
          {
            "id": "k8",
            "type": "fix",
            "p": 8
          },
          {
            "id": "k9",
            "type": "fix",
            "p": 9
          },
          {
            "id": "k10",
            "type": "fix",
            "p": 10
          },
          {
            "id": "k11",
            "type": "fix",
            "p": 11
          },
          {
            "id": "k12",
            "type": "fix",
            "p": 12
          },
          {
            "id": "k13",
            "type": "fix",
            "p": 13
          },
          {
            "id": "k14",
            "type": "fix",
            "p": 14
          },
          {
            "id": "k15",
            "type": "fix",
            "p": 15
          },
          {
            "id": "k16",
            "type": "fix",
            "p": 16
          },
          {
            "id": "k17",
            "type": "fix",
            "p": 17
          },
          {
            "id": "k18",
            "type": "fix",
            "p": 18
          },
          {
            "id": "k19",
            "type": "fix",
            "p": 19
          },
          {
            "id": "k20",
            "type": "fix",
            "p": 20
          },
          {
            "id": "k21",
            "type": "fix",
            "p": 21
          },
          {
            "id": "k22",
            "type": "fix",
            "p": 22
          },
          {
            "id": "k23",
            "type": "fix",
            "p": 23
          },
          {
            "id": "k24",
            "type": "fix",
            "p": 24
          },
          {
            "id": "k25",
            "type": "fix",
            "p": 25
          },
          {
            "id": "k26",
            "type": "fix",
            "p": 26
          },
          {
            "id": "k27",
            "type": "fix",
            "p": 27
          },
          {
            "id": "k28",
            "type": "fix",
            "p": 28
          },
          {
            "id": "k29",
            "type": "fix",
            "p": 29
          },
          {
            "id": "k30",
            "type": "fix",
            "p": 30
          },
          {
            "id": "k31",
            "type": "fix",
            "p": 31
          },
          {
            "id": "k32",
            "type": "fix",
            "p": 32
          },
          {
            "id": "k33",
            "type": "fix",
            "p": 33
          },
          {
            "id": "k34",
            "type": "fix",
            "p": 34
          },
          {
            "id": "k35",
            "type": "fix",
            "p": 35
          },
          {
            "id": "k36",
            "type": "fix",
            "p": 36
          },
          {
            "id": "k37",
            "type": "fix",
            "p": 37
          },
          {
            "id": "k38",
            "type": "fix",
            "p": 38
          },
          {
            "id": "k39",
            "type": "fix",
            "p": 39
          },
          {
            "id": "k40",
            "type": "fix",
            "p": 40
          },
          {
            "id": "k41",
            "type": "fix",
            "p": 41
          },
          {
            "id": "k42",
            "type": "fix",
            "p": 42
          },
          {
            "id": "k43",
            "type": "fix",
            "p": 43
          },
          {
            "id": "k44",
            "type": "fix",
            "p": 44
          },
          {
            "id": "k45",
            "type": "fix",
            "p": 45
          },
          {
            "id": "k46",
            "type": "fix",
            "p": 46
          },
          {
            "id": "k47",
            "type": "fix",
            "p": 47
          },
          {
            "id": "k48",
            "type": "fix",
            "p": 48
          },
          {
            "id": "k49",
            "type": "fix",
            "p": 49
          },
          {
            "id": "k50",
            "type": "fix",
            "p": 50
          },
          {
            "id": "k51",
            "type": "fix",
            "p": 51
          },
          {
            "id": "k52",
            "type": "fix",
            "p": 52
          },
          {
            "id": "k53",
            "type": "fix",
            "p": 53
          },
          {
            "id": "k54",
            "type": "fix",
            "p": 54
          },
          {
            "id": "k55",
            "type": "fix",
            "p": 55
          },
          {
            "id": "k56",
            "type": "fix",
            "p": 56
          },
          {
            "id": "k57",
            "type": "fix",
            "p": 57
          },
          {
            "id": "k58",
            "type": "fix",
            "p": 58
          },
          {
            "id": "k59",
            "type": "fix",
            "p": 59
          },
          {
            "id": "k60",
            "type": "fix",
            "p": 60
          },
          {
            "id": "k61",
            "type": "fix",
            "p": 61
          },
          {
            "id": "k62",
            "type": "fix",
            "p": 62
          },
          {
            "id": "k63",
            "type": "fix",
            "p": 63
          },
          {
            "id": "k64",
            "type": "fix",
            "p": 64
          },
          {
            "id": "k65",
            "type": "fix",
            "p": 65
          },
          {
            "id": "k66",
            "type": "fix",
            "p": 66
          },
          {
            "id": "k67",
            "type": "fix",
            "p": 67
          },
          {
            "id": "k68",
            "type": "fix",
            "p": 68
          },
          {
            "id": "k69",
            "type": "fix",
            "p": 69
          },
          {
            "id": "k70",
            "type": "fix",
            "p": 70
          },
          {
            "id": "k71",
            "type": "fix",
            "p": 71
          },
          {
            "id": "k72",
            "type": "fix",
            "p": 72
          },
          {
            "id": "k73",
            "type": "fix",
            "p": 73
          },
          {
            "id": "k74",
            "type": "fix",
            "p": 74
          },
          {
            "id": "k75",
            "type": "fix",
            "p": 75
          },
          {
            "id": "k76",
            "type": "fix",
            "p": 76
          },
          {
            "id": "k77",
            "type": "fix",
            "p": 77
          },
          {
            "id": "k78",
            "type": "fix",
            "p": 78
          },
          {
            "id": "k79",
            "type": "fix",
            "p": 79
          },
          {
            "id": "k80",
            "type": "fix",
            "p": 80
          },
          {
            "id": "k81",
            "type": "fix",
            "p": 81
          },
          {
            "id": "k82",
            "type": "fix",
            "p": 82
          },
          {
            "id": "k83",
            "type": "fix",
            "p": 83
          },
          {
            "id": "k84",
            "type": "fix",
            "p": 84
          },
          {
            "id": "k85",
            "type": "fix",
            "p": 85
          },
          {
            "id": "k86",
            "type": "fix",
            "p": 86
          },
          {
            "id": "k87",
            "type": "fix",
            "p": 87
          },
          {
            "id": "k88",
            "type": "fix",
            "p": 88
          },
          {
            "id": "k89",
            "type": "fix",
            "p": 89
          },
          {
            "id": "k90",
            "type": "fix",
            "p": 90
          },
          {
            "id": "k91",
            "type": "fix",
            "p": 91
          },
          {
            "id": "k92",
            "type": "fix",
            "p": 92
          },
          {
            "id": "k93",
            "type": "fix",
            "p": 93
          },
          {
            "id": "k94",
            "type": "fix",
            "p": 94
          },
          {
            "id": "k95",
            "type": "fix",
            "p": 95
          },
          {
            "id": "k96",
            "type": "fix",
            "p": 96
          },
          {
            "id": "k97",
            "type": "fix",
            "p": 97
          },
          {
            "id": "k98",
            "type": "fix",
            "p": 98
          },
          {
            "id": "k99",
            "type": "fix",
            "p": 99
          },
          {
            "id": "k100",
            "type": "fix",
            "p": 100
          },
          {
            "id": "k101",
            "type": "fix",
            "p": 101
          },
          {
            "id": "k102",
            "type": "fix",
            "p": 102
          },
          {
            "id": "k103",
            "type": "fix",
            "p": 103
          },
          {
            "id": "k104",
            "type": "fix",
            "p": 104
          },
          {
            "id": "k105",
            "type": "fix",
            "p": 105
          },
          {
            "id": "k106",
            "type": "fix",
            "p": 106
          },
          {
            "id": "k107",
            "type": "fix",
            "p": 107
          },
          {
            "id": "k108",
            "type": "fix",
            "p": 108
          },
          {
            "id": "k109",
            "type": "fix",
            "p": 109
          },
          {
            "id": "k110",
            "type": "fix",
            "p": 110
          },
          {
            "id": "k111",
            "type": "fix",
            "p": 111
          },
          {
            "id": "k112",
            "type": "fix",
            "p": 112
          },
          {
            "id": "k113",
            "type": "fix",
            "p": 113
          },
          {
            "id": "k114",
            "type": "fix",
            "p": 114
          },
          {
            "id": "k115",
            "type": "fix",
            "p": 115
          },
          {
            "id": "k116",
            "type": "fix",
            "p": 116
          },
          {
            "id": "k117",
            "type": "fix",
            "p": 117
          },
          {
            "id": "k118",
            "type": "fix",
            "p": 118
          },
          {
            "id": "k119",
            "type": "fix",
            "p": 119
          },
          {
            "id": "k120",
            "type": "fix",
            "p": 120
          },
          {
            "id": "k121",
            "type": "fix",
            "p": 121
          },
          {
            "id": "k122",
            "type": "fix",
            "p": 122
          },
          {
            "id": "k123",
            "type": "fix",
            "p": 123
          },
          {
            "id": "k124",
            "type": "fix",
            "p": 124
          },
          {
            "id": "k125",
            "type": "fix",
            "p": 125
          },
          {
            "id": "k126",
            "type": "fix",
            "p": 126
          },
          {
            "id": "k127",
            "type": "fix",
            "p": 127
          },
          {
            "id": "k128",
            "type": "fix",
            "p": 128
          },
          {
            "id": "k129",
            "type": "fix",
            "p": 129
          },
          {
            "id": "k130",
            "type": "fix",
            "p": 130
          },
          {
            "id": "k131",
            "type": "fix",
            "p": 131
          },
          {
            "id": "k132",
            "type": "fix",
            "p": 132
          },
          {
            "id": "k133",
            "type": "fix",
            "p": 133
          },
          {
            "id": "k134",
            "type": "fix",
            "p": 134
          },
          {
            "id": "k135",
            "type": "fix",
            "p": 135
          },
          {
            "id": "k136",
            "type": "fix",
            "p": 136
          },
          {
            "id": "k137",
            "type": "fix",
            "p": 137
          },
          {
            "id": "k138",
            "type": "fix",
            "p": 138
          }
        ],
        "counters": {
          "k": 138,
          "p": 138,
          "s": 46
        }
      }
    },
    {
      "id": 24,
      "name": "PupilS",
      "suppressed": false,
      "type": "sketch",
      "plane": {
        "type": "custom",
        "plane": {
          "origin": [0.0, 6.0, 2.6],
          "x_dir": [-1.0, 0.0, 0.0],
          "y_dir": [0.0, -1.0, 0.0]
        }
      },
      "sketch": {
        "points": [
          {
            "id": "origin",
            "pos": [0.0, 0.0],
            "fixed": true
          },
          {
            "id": "p1",
            "pos": [6.855120847820336, 13.929557178245116],
            "fixed": false
          },
          {
            "id": "p2",
            "pos": [8.18395590456788, 14.14241520157093],
            "fixed": false
          },
          {
            "id": "p3",
            "pos": [8.816252211372126, 12.364678226185422],
            "fixed": false
          },
          {
            "id": "p4",
            "pos": [8.388862094540976, 11.214089791802149],
            "fixed": false
          },
          {
            "id": "p5",
            "pos": [8.236856522240672, 10.804821484664288],
            "fixed": false
          },
          {
            "id": "p6",
            "pos": [7.909994319689615, 10.352236611631383],
            "fixed": false
          },
          {
            "id": "p7",
            "pos": [7.433428391335104, 10.30896189749082],
            "fixed": false
          },
          {
            "id": "p8",
            "pos": [5.598940436863907, 10.142182655856256],
            "fixed": false
          },
          {
            "id": "p9",
            "pos": [5.09194828299664, 13.647141538960293],
            "fixed": false
          },
          {
            "id": "p10",
            "pos": [-1.2409755026140257, 13.451861252519425],
            "fixed": false
          },
          {
            "id": "p11",
            "pos": [0.0901195488758626, 13.62177937574058],
            "fixed": false
          },
          {
            "id": "p12",
            "pos": [0.6146894396280862, 11.803990271310088],
            "fixed": false
          },
          {
            "id": "p13",
            "pos": [0.21730703076480884, 10.711240961629189],
            "fixed": false
          },
          {
            "id": "p14",
            "pos": [0.07639217340380755, 10.323693715070586],
            "fixed": false
          },
          {
            "id": "p15",
            "pos": [-0.26064000548781285, 9.872322542917827],
            "fixed": false
          },
          {
            "id": "p16",
            "pos": [-0.7129737679937951, 9.83122412001064],
            "fixed": false
          },
          {
            "id": "p17",
            "pos": [-2.583998304132985, 9.661138589771529],
            "fixed": false
          },
          {
            "id": "p18",
            "pos": [-3.08245270008471, 13.216738095806006],
            "fixed": false
          }
        ],
        "curves": [
          {
            "id": "s1",
            "type": "spline",
            "pts": [1, 2, 3, 4],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s2",
            "type": "spline",
            "pts": [4, 5, 6, 7],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s3",
            "type": "spline",
            "pts": [7, 8, 9, 1],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s4",
            "type": "spline",
            "pts": [10, 11, 12, 13],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s5",
            "type": "spline",
            "pts": [13, 14, 15, 16],
            "control": true,
            "degree": 3,
            "construction": false
          },
          {
            "id": "s6",
            "type": "spline",
            "pts": [16, 17, 18, 10],
            "control": true,
            "degree": 3,
            "construction": false
          }
        ],
        "constraints": [
          {
            "id": "k1",
            "type": "fix",
            "p": 1
          },
          {
            "id": "k2",
            "type": "fix",
            "p": 2
          },
          {
            "id": "k3",
            "type": "fix",
            "p": 3
          },
          {
            "id": "k4",
            "type": "fix",
            "p": 4
          },
          {
            "id": "k5",
            "type": "fix",
            "p": 5
          },
          {
            "id": "k6",
            "type": "fix",
            "p": 6
          },
          {
            "id": "k7",
            "type": "fix",
            "p": 7
          },
          {
            "id": "k8",
            "type": "fix",
            "p": 8
          },
          {
            "id": "k9",
            "type": "fix",
            "p": 9
          },
          {
            "id": "k10",
            "type": "fix",
            "p": 10
          },
          {
            "id": "k11",
            "type": "fix",
            "p": 11
          },
          {
            "id": "k12",
            "type": "fix",
            "p": 12
          },
          {
            "id": "k13",
            "type": "fix",
            "p": 13
          },
          {
            "id": "k14",
            "type": "fix",
            "p": 14
          },
          {
            "id": "k15",
            "type": "fix",
            "p": 15
          },
          {
            "id": "k16",
            "type": "fix",
            "p": 16
          },
          {
            "id": "k17",
            "type": "fix",
            "p": 17
          },
          {
            "id": "k18",
            "type": "fix",
            "p": 18
          }
        ],
        "counters": {
          "k": 18,
          "p": 18,
          "s": 6
        }
      }
    },
    {
      "id": 25,
      "name": "Ghost",
      "suppressed": false,
      "param_names": [
        "d34"
      ],
      "name_kept_by": [],
      "type": "extrude",
      "sketch": 23,
      "profiles": {
        "type": "curves",
        "loops": [
          [
            "s1",
            "s22",
            "s21",
            "s20",
            "s19",
            "s18",
            "s17",
            "s16",
            "s15",
            "s14",
            "s13",
            "s12",
            "s11",
            "s10",
            "s9",
            "s8",
            "s7",
            "s6",
            "s5",
            "s4",
            "s3",
            "s2"
          ]
        ]
      },
      "extent": {
        "distance": "1",
        "convention": "total_distance",
        "direction": "positive"
      },
      "operation": "cut",
      "targets": [
        "Sleeve"
      ]
    },
    {
      "id": 26,
      "name": "Pupils",
      "suppressed": false,
      "param_names": [
        "d35"
      ],
      "name_kept_by": [],
      "type": "extrude",
      "sketch": 24,
      "profiles": {
        "type": "whole_boundaries",
        "profiles": [
          {
            "outer": [
              "s1",
              "s2",
              "s3"
            ],
            "holes": []
          },
          {
            "outer": [
              "s4",
              "s5",
              "s6"
            ],
            "holes": []
          }
        ]
      },
      "extent": {
        "distance": "1",
        "convention": "total_distance",
        "direction": "positive"
      },
      "operation": "cut",
      "targets": [
        "Sleeve"
      ]
    }
  ],
  "next_id": 27,
  "next_component_color_index": 0,
  "appearances": {
    "bodies": {
      "Sleeve": {
        "name": "Custom",
        "color": [220, 59, 52],
        "opacity": 1.0
      }
    }
  }
}