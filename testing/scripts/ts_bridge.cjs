const fs = require('node:fs');
const path = require('node:path');
const Module = require('node:module');
const ts = require(path.resolve(__dirname, '../../node_modules/typescript'));

const root = path.resolve(__dirname, '../..');
const config = JSON.parse(fs.readFileSync(0, 'utf8'));
const fetchCalls = [];
const serviceCalls = [];
const geoCalls = [];

process.env.EXPO_PUBLIC_DIRECTIONS_PROVIDER = 'osrm';
process.env.EXPO_PUBLIC_TOMTOM_API_KEY = '';
process.env.EXPO_PUBLIC_GOOGLE_DIRECTIONS_API_KEY = '';
process.env.EXPO_PUBLIC_GOOGLE_MAPS_API_KEY = '';
globalThis.__testingConfig = config;

require.extensions['.ts'] = (module, filename) => {
  const source = fs.readFileSync(filename, 'utf8');
  const output = ts.transpileModule(source, {
    compilerOptions: {
      module: ts.ModuleKind.CommonJS,
      target: ts.ScriptTarget.ES2020,
      esModuleInterop: true,
    },
    fileName: filename,
  }).outputText;
  module._compile(output, filename);
};

if (config.live !== true) {
  global.fetch = async (url, options) => {
    fetchCalls.push({ url: String(url), method: options?.method ?? 'GET' });
    const mock = config.fetch ?? {};
    if (mock.throw) throw new Error(mock.throw);
    const status = mock.status ?? 200;
    return {
      ok: status >= 200 && status < 300,
      status,
      json: async () => mock.json ?? {},
    };
  };
}

function makeSupabaseClient() {
  const mock = config.supabase ?? {};
  const client = {
    auth: {
      getUser: async () => ({ data: { user: mock.user ?? null } }),
    },
    from(table) {
      const builder = {
        select() { return this; },
        order() { return this; },
        limit(limit) {
          serviceCalls.push({ operation: 'select', table, limit });
          return Promise.resolve({
            data: mock.tables?.[table] ?? [],
            error: mock.readError ?? null,
          });
        },
        delete() { return this; },
        eq() { return this; },
        insert(values) {
          serviceCalls.push({ operation: 'insert', table, values });
          return Promise.resolve({ error: mock.writeError ?? null });
        },
        upsert(values) {
          serviceCalls.push({ operation: 'upsert', table, values });
          return Promise.resolve({ error: mock.writeError ?? null });
        },
      };
      return builder;
    },
    rpc(name, args) {
      serviceCalls.push({ operation: 'rpc', name, args });
      return Promise.resolve({
        data: mock.rpcData ?? [],
        error: mock.rpcError ?? null,
      });
    },
  };
  return client;
}

const originalLoad = Module._load;
Module._load = function (request, parent, isMain) {
  if (request === '@supabase/supabase-js') {
    return { createClient: () => makeSupabaseClient() };
  }
  if (request === 'expo-secure-store') {
    return {
      getItemAsync: async () => null,
      setItemAsync: async () => {},
      deleteItemAsync: async () => {},
    };
  }
  if (request === 'react-native') {
    return { Platform: { OS: 'web' } };
  }
  if (request === 'expo-location') {
    return {
      geocodeAsync: async (query) => {
        geoCalls.push(query);
        return config.geocode ?? [];
      },
    };
  }
  return originalLoad.call(this, request, parent, isMain);
};

async function main() {
  const modulePath = path.resolve(root, config.module);
  if (!modulePath.startsWith(root + path.sep)) {
    throw new Error('Requested module must be inside the repository.');
  }
  const loaded = require(modulePath);
  const fn = loaded[config.export];
  if (typeof fn !== 'function') {
    throw new Error(`Export ${config.export} is not a function.`);
  }

  let result;
  let error = null;
  try {
    result = await fn(...(config.args ?? []));
  } catch (caught) {
    error = caught instanceof Error ? caught.message : String(caught);
  }
  process.stdout.write(JSON.stringify({
    result: result === undefined ? null : result,
    error,
    fetchCalls,
    serviceCalls,
    geoCalls,
  }));
}

main().catch((error) => {
  process.stderr.write(error.stack ?? String(error));
  process.exitCode = 1;
});
