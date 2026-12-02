import {Gancho, Titulo, Citacao, Cta} from './textos';
import {Lista, Passos, Comparacao} from './listas';
import {Numero, Grafico, Calendario} from './dados';
import {Imagem, Celular} from './midia';

/** Tipos de cena disponíveis no roteiro ("tipo": "..."). Para criar um novo, faça o componente e registre aqui. */
export const CENAS = {
  gancho: Gancho, titulo: Titulo, citacao: Citacao, cta: Cta,
  lista: Lista, passos: Passos, comparacao: Comparacao,
  numero: Numero, grafico: Grafico, calendario: Calendario,
  imagem: Imagem, celular: Celular,
};
