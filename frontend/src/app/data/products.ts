export interface Product {
  id: string;
  name: string;
  name_uz?: string;
  price: number;
  category: string;
  image: string;
  images: string[];
  description: string;
  description_uz?: string;
  characteristics?: string | Record<string, string>;
  characteristics_uz?: string | Record<string, string>;
  featured?: boolean;
}
