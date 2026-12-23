
window.hiddenApps = {
    'ATIS_GTFS': true,
    'ATIS-GTFS': true,
    "BUSConsoleAPI": true,
    "InventoryApp": true,
    "PCSAuthADMIN": true,
    "RailDataInternal": true,
    "njtransit.com": true,
    "Passcomm Hub": true
}

window.appInfo = {
    "BUSDATA": {
        appname: "BUSDATA",
        description: "Make requests for targeted information about bus services",
        tokenCodeCurl: `curl -X 'POST' \\
            'https://pcsdata.njtransit.com/api/BUSDV2/authenticateUser' \\
            -H 'accept: text/plain' \\
            -H 'Content-Type: multipart/form-data' \\
            -F 'username=USERNAME' \\
            -F 'password=PASSWORD'`,
        tokenCodeJS: `const body = new FormData();
body.append("username", "USERNAME");
body.append("password", "PASSWORD");

const res = await fetch("https://pcsdata.njtransit.com/api/BUSDV2/authenticateUser", {
    method: "POST",
    body, // multipart/form-data
});
const data = await res.json();`,
        exampleCodeCurl: `curl -X 'POST' \\
            'https://pcsdata.njtransit.com/api/BUSDV2/getBusRoutes' \\
            -H 'accept: text/plain' \\
            -H 'Content-Type: multipart/form-data' \\
            -F 'token=TOKEN' \\
            -F 'mode=ALL'`,
        exampleCodeJS: `const body = new FormData();
body.append("token", "TOKEN");

const res = await fetch("https://pcsdata.njtransit.com/api/BUSDV2/getBusRoutes", {
    method: "POST",
    body, // multipart/form-data
});
const data = await res.json();`,
        docURL: "https://developer.njtransit.com/registration/files/NJTRANSIT_BUSDATA_V1.pdf",
        docLabel: "",
        docURL2: "",
        doc2Label: "",
        deprecatedDoc: "",
        deprecatedMessage: "",
        tokenLife: "24",
        exampleText: ""
    },
    "RailData": {
        appname: "RailData",
        description: "Make requests for targeted information about rail services",
        tokenCodeCurl: `curl -X 'POST' \\
  'https://raildata.njt.gov/api/TrainData/getToken' \\
  -H 'accept: text/plain' \\
  -H 'Content-Type: multipart/form-data' \\
  -F 'username=USERNAME' \\
  -F 'password=PASSWORD'`,
        tokenCodeJS: `const body = new FormData();
body.append("username", "USERNAME");
body.append("password", "PASSWORD");

const res = await fetch("https://raildata.njt.gov/api/TrainData/getToken", {
    method: "POST",
    body, // multipart/form-data
});
const data = await res.json();`,
        exampleCodeCurl: `curl -X 'POST' \\
  'https://raildata.njt.gov/api/TrainData/getTrainSchedule19Rec' \\
  -H 'accept: text/plain' \\
  -H 'Content-Type: multipart/form-data' \\
  -F 'token=TOKEN' \\
  -F 'station=STATION_2CODE' \\
  -F 'line='`,
        exampleCodeJS: `const body = new FormData();
body.append("token", "TOKEN");
body.append("station", "STATION_2CODE");
body.append("line", "");

const res = await fetch("https://raildata.njt.gov/api/TrainData/getTrainSchedule19Rec", {
    method: "POST",
    body, // multipart/form-data
});
const data = await res.json();`,
        docURL: "https://developer.njtransit.com/registration/files/NJTRANSIT_RailData_API_V2_1.pdf",
        docLabel: "",
        docURL2: "",
        doc2Label: "",
        deprecatedDoc: "",
        deprecatedMessage: "",
        tokenLife: "24",
        exampleText: "get the next 19 trains departing from this station"
    },
    "GTFS-BUS": {
        appname: "GTFS-BUS",
        description: "Pull the full NJT Bus schedule",
        tokenCodeCurl: `curl -X 'POST' \
  'https://pcsdata.njtransit.com/api/GTFSG2/authenticateUser' \\
  -H 'accept: text/plain' \\
  -H 'Content-Type: multipart/form-data' \\
  -F 'username=USERNAME' \\
  -F 'password=PASSWORD'`,
        tokenCodeJS: `const body = new FormData();
body.append("username", "USERNAME");
body.append("password", "PASSWORD");

const res = await fetch("https://pcsdata.njtransit.com/api/GTFSG2/authenticateUser", {
    method: "POST",
    body, // multipart/form-data
});
const data = await res.json();`,
        exampleCodeCurl: `curl -X 'POST' \\
  'https://pcsdata.njtransit.com/api/GTFSG2/getGTFS' \\
  -H 'accept: */*' \\
  -H 'Content-Type: multipart/form-data' \\
  -F 'token=TOKEN'`,
        exampleCodeJS: `const body = new FormData();
body.append("token", "TOKEN");

const res = await fetch("https://pcsdata.njtransit.com/api/GTFSG2/getGTFS", {
    method: "POST",
    body, // multipart/form-data
});
const data = await res.json();`,
        docURL: "https://developer.njtransit.com/registration/files/NJTRANSIT_BUS_GTFSRT_G2 3.pdf",
        docLabel: "",
        docURL2: "",
        doc2Label: "",
        deprecatedDoc: "https://developer.njtransit.com/registration/files/NJTRANSIT_BUS_GTFSRT_V1.pdf",
        deprecatedMessage: "The old version of GTFS will be deprecated soon. Please switch the newer version.",
        tokenLife: "24",
        exampleText: "get Bus GTFS dataset"
    },
    "GTFS-RAIL": {
        appname: "GTFS-RAIL",
        description: "Pull the full NJT Rail schedule",
        tokenCodeCurl: `curl -X 'POST' \\
  'https://raildata.njt.gov/api/GTFSRT/getToken' \\
  -H 'accept: text/plain' \\
  -H 'Content-Type: multipart/form-data' \\
  -F 'username=USERNAME' \\
  -F 'password=PASSWORD'`,
        tokenCodeJS: `const body = new FormData();
body.append("username", "USERNAME");
body.append("password", "PASSWORD");

const res = await fetch("https://raildata.njt.gov/api/GTFSRT/getToken", {
    method: "POST",
    body, // multipart/form-data
});
const data = await res.json();`,
        exampleCodeCurl: `curl -X 'POST' \\
  'https://raildata.njt.gov/api/GTFSRT/getGTFS' \\
  -H 'accept: */*' \\
  -H 'Content-Type: multipart/form-data' \\
  -F 'token=TOKEN'`,
        exampleCodeJS: `const body = new FormData();
body.append("token", "TOKEN");

const res = await fetch("https://raildata.njt.gov/api/GTFSRT/getGTFS", {
    method: "POST",
    body, // multipart/form-data
});
const data = await res.json();`,
        docURL: "https://developer.njtransit.com/registration/files/NJTRANSIT_Rail_GTFSRT_V1.pdf",
        docLabel: "",
        docURL2: "",
        doc2Label: "",
        deprecatedDoc: "",
        deprecatedMessage: "",
        tokenLife: "",
        exampleText: "get rail GTFS dataset"
    },
    "ATIS_GTFS": {
        appname: "ATIS_GTFS",
        description: "NJT full schedule across modes",
        tokenCodeCurl: ``,
        tokenCodeJS: "",
        exampleCodeCurl: ``,
        exampleCodeJS: "",
        docURL: "https://www.njtransit.com/bus_data.zip",
        docLabel: "Bus Data (zip)",
        docURL2: "https://www.njtransit.com/rail_data.zip",
        doc2Label: "Rail Data (zip)",
        deprecatedDoc: "",
        deprecatedMessage: "",
        tokenLife: "",
        exampleText: ""
    }
}
