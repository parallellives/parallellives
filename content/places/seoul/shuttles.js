// The shuttle buses between the Ramada Plaza in Suwon and the two places of Samsung. src/life/shuttle.js drives them by the clock, the same for everybody in the game; the ways are in lines.js (made by tools/map/lines.mjs).
// at: a point at the kerb and the way the bus looks when it stands there. back: which stop you take to get home
export const BOX = [2, 30, 9, 39]; // the tiles the ways may use
export const LINES = {
  dsr: { no: 'DSR', name: 'Ramada Plaza – Samsung DSR', col: 0x1d3f9a, stops: [{ id: 'ramada', sign: '라마다프라자 수원', name: 'Ramada Plaza Suwon', ko: '라마다프라자 수원', at: [4838, 32008, 1, .1] }, { id: 'dsr', sign: '삼성 DSR타워  DSR', name: 'Samsung DSR Tower', ko: '삼성전자 DSR타워', at: [8128, 37742, .81, -.58] }] },
  city: { no: 'CITY', name: 'Ramada Plaza – Samsung Digital City', col: 0x0f7a5a, stops: [{ id: 'ramada', sign: '라마다프라자 수원', name: 'Ramada Plaza Suwon', ko: '라마다프라자 수원', at: [4806, 32005, 1, .1] }, { id: 'city', sign: '삼성 디지털시티', name: 'Samsung Digital City', ko: '삼성 디지털시티', at: [6987, 34181, -.53, .85] }] },
};
