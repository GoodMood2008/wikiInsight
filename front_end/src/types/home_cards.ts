/**
 * GET /wikiinsight/home/cards 响应
 */
export type HomeCardFixed = {
  kind: 'manual';
  id: string;
  title: string;
  href: string;
};

export type HomeCardItem = HomeCardFixed;

export interface HomeCardsResponse {
  items: HomeCardItem[];
  total: number;
}
