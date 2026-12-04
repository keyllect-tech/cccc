import { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router';
import { SlidersHorizontal, Loader2 } from 'lucide-react';
import { Product } from '../data/products';
import { ProductCard } from '../components/ProductCard';
import { SEO } from '../components/SEO';
import { useLanguage } from '../context/LanguageContext';
import api from '../services/api';

export function Catalog() {
  const [searchParams] = useSearchParams();
  const categoryParam = searchParams.get('category');
  const { language } = useLanguage();

  const [products, setProducts] = useState<Product[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [categories, setCategories] = useState<Array<{ id: number; name: string; name_uz: string; slug: string }>>([]);
  const [selectedCategory, setSelectedCategory] = useState<string | null>(categoryParam);
  const [priceRange, setPriceRange] = useState<[number, number]>([0, 10000000]); // Increased for UZS
  const [showFilters, setShowFilters] = useState(false);
  const [productCount, setProductCount] = useState(0);
  const [hasNextPage, setHasNextPage] = useState(false);
  const [page, setPage] = useState(1);

  useEffect(() => {
    setSelectedCategory(categoryParam);
    setPage(1);
  }, [categoryParam]);

  const selectCategory = (category: string | null) => {
    setSelectedCategory(category);
    setPage(1);
  };

  const selectPriceRange = (range: [number, number]) => {
    setPriceRange(range);
    setPage(1);
  };

  useEffect(() => {
    const fetchCategories = async () => {
      try {
        const response = await api.get('catalog/categories/');
        if (Array.isArray(response.data)) {
          setCategories(response.data);
        } else if (response.data && response.data.results) {
          setCategories(response.data.results);
        }
      } catch (err) {
        console.error('Failed to fetch categories for filter:', err);
      }
    };
    fetchCategories();
  }, []);

  useEffect(() => {
    const fetchProducts = async () => {
      try {
        setLoading(true);
        setError(null);
        const params: Record<string, string | number> = { page };
        if (selectedCategory) params.category = selectedCategory;
        if (priceRange[0] > 0) params.min_price = priceRange[0];
        if (priceRange[1] < 10000000) params.max_price = priceRange[1];
        const response = await api.get('catalog/products/', { params });
        if (response.data && Array.isArray(response.data.results)) {
          const mappedProducts = response.data.results.map((p: any) => ({
            id: p.id.toString(),
            name: p.name,
            name_uz: p.name_uz,
            price: parseFloat(p.price),
            category: p.category_slug || (p.category_name || '').toLowerCase(),
            image: p.image || '',
            images: p.image ? [p.image] : [],
            description: '', // Not in list view
            featured: p.is_new
          }));
          setProducts(mappedProducts);
          setProductCount(response.data.count || 0);
          setHasNextPage(Boolean(response.data.next));
        } else {
          throw new Error('The products endpoint returned an unexpected response.');
        }
      } catch (err) {
        console.error('Failed to fetch products:', err);
        setProducts([]);
        setProductCount(0);
        setHasNextPage(false);
        setError(language === 'uz' ? "Mahsulotlarni yuklashda xatolik yuz berdi." : "Не удалось загрузить товары. Пожалуйста, попробуйте позже.");
      } finally {
        setLoading(false);
      }
    };

    fetchProducts();
  }, [language, page, priceRange, selectedCategory]);

  const filteredProducts = products;

  const activeCategoryObj = categories.find(c => c.slug === selectedCategory);
  const currentCategoryTitle = activeCategoryObj 
    ? (language === 'uz' ? (activeCategoryObj.name_uz || activeCategoryObj.name) : activeCategoryObj.name)
    : (language === 'uz' ? 'Katalog' : 'Каталог');

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
      <SEO
        title={`${currentCategoryTitle} — Silver jewelry ${language === 'uz' ? 'Toshkentda' : 'в Ташкенте'}`}
        description="Anori Tashkent silver jewelry katalogi."
        keywords="silver jewelry, silver rings, silver necklace, silver chain, kumush taqinchoqlar, Tashkent"
      />
      <div className="mb-12">
        <h1 className="text-4xl tracking-tight mb-4">
          {currentCategoryTitle}
        </h1>
        <p className="text-gray-600">
          {language === 'uz' ? 'Kolleksiyamizdan taqinchoq tanlang' : 'Выберите украшение из нашей коллекции'}
        </p>
      </div>

      <div className="flex flex-col lg:flex-row gap-8">
        {/* Filters - Desktop */}
        <aside className="hidden lg:block lg:w-64 flex-shrink-0">
          <div className="sticky top-24">
            <h3 className="text-lg mb-6 flex items-center space-x-2">
              <SlidersHorizontal className="w-5 h-5" />
              <span>{language === 'uz' ? 'Filtrlar' : 'Фильтры'}</span>
            </h3>

            {/* Category Filter */}
            <div className="mb-8">
              <h4 className="text-sm tracking-wider uppercase mb-4 text-gray-700">
                {language === 'uz' ? 'Kategoriya' : 'Категория'}
              </h4>
              <div className="space-y-3">
                <label className="flex items-center space-x-3 cursor-pointer">
                  <input
                    type="radio"
                    name="category"
                    checked={!selectedCategory}
                    onChange={() => selectCategory(null)}
                    className="w-4 h-4 text-[#C8102E] border-gray-300 focus:ring-[#C8102E]"
                  />
                  <span className="text-sm text-gray-700">
                    {language === 'uz' ? 'Barcha taqinchoqlar' : 'Все украшения'}
                  </span>
                </label>
                {categories.map((cat) => (
                  <label key={cat.id} className="flex items-center space-x-3 cursor-pointer">
                    <input
                      type="radio"
                      name="category"
                      checked={selectedCategory === cat.slug}
                      onChange={() => selectCategory(cat.slug)}
                      className="w-4 h-4 text-[#C8102E] border-gray-300 focus:ring-[#C8102E]"
                    />
                    <span className="text-sm text-gray-700">
                      {language === 'uz' ? (cat.name_uz || cat.name) : cat.name}
                    </span>
                  </label>
                ))}
              </div>
            </div>

            {/* Price Filter */}
            <div>
              <h4 className="text-sm tracking-wider uppercase mb-4 text-gray-700">
                {language === 'uz' ? 'Narx' : 'Цена'}
              </h4>
              <div className="space-y-3">
                <label className="flex items-center space-x-3 cursor-pointer">
                  <input
                    type="radio"
                    name="price"
                    checked={priceRange[0] === 0 && priceRange[1] === 10000000}
                    onChange={() => selectPriceRange([0, 10000000])}
                    className="w-4 h-4 text-yellow-700 border-gray-300 focus:ring-yellow-700"
                  />
                  <span className="text-sm text-gray-700">
                    {language === 'uz' ? 'Barcha narxlar' : 'Все цены'}
                  </span>
                </label>
                <label className="flex items-center space-x-3 cursor-pointer">
                  <input
                    type="radio"
                    name="price"
                    checked={priceRange[0] === 105000 && priceRange[1] === 300000}
                    onChange={() => selectPriceRange([105000, 300000])}
                    className="w-4 h-4 text-yellow-700 border-gray-300 focus:ring-yellow-700"
                  />
                  <span className="text-sm text-gray-700">
                    {language === 'uz' ? '105 000 - 300 000 so\'m' : '105 000 - 300 000 сум'}
                  </span>
                </label>
                <label className="flex items-center space-x-3 cursor-pointer">
                  <input
                    type="radio"
                    name="price"
                    checked={priceRange[0] === 300000 && priceRange[1] === 700000}
                    onChange={() => selectPriceRange([300000, 700000])}
                    className="w-4 h-4 text-yellow-700 border-gray-300 focus:ring-yellow-700"
                  />
                  <span className="text-sm text-gray-700">
                    {language === 'uz' ? '300 000 - 700 000 so\'m' : '300 000 - 700 000 сум'}
                  </span>
                </label>
                <label className="flex items-center space-x-3 cursor-pointer">
                  <input
                    type="radio"
                    name="price"
                    checked={priceRange[0] === 700000 && priceRange[1] === 10000000}
                    onChange={() => selectPriceRange([700000, 10000000])}
                    className="w-4 h-4 text-yellow-700 border-gray-300 focus:ring-yellow-700"
                  />
                  <span className="text-sm text-gray-700">
                    {language === 'uz' ? '700 000 so\'mdan yuqori' : 'От 700 000 сум'}
                  </span>
                </label>
              </div>
            </div>
          </div>
        </aside>

        {/* Mobile Filter Button */}
        <div className="lg:hidden">
          <button
            onClick={() => setShowFilters(!showFilters)}
            className="flex items-center space-x-2 text-sm border border-gray-300 px-4 py-2 rounded-lg hover:border-gray-400 transition-colors"
          >
            <SlidersHorizontal className="w-4 h-4" />
            <span>{language === 'uz' ? 'Filtrlar' : 'Фильтры'}</span>
          </button>

          {showFilters && (
            <div className="mt-6 p-6 border border-gray-200 rounded-lg bg-white">
              <div className="mb-6">
                <h4 className="text-sm tracking-wider uppercase mb-4 text-gray-700">
                  {language === 'uz' ? 'Kategoriya' : 'Категория'}
                </h4>
                <div className="space-y-3">
                  <label className="flex items-center space-x-3 cursor-pointer">
                    <input
                      type="radio"
                      name="category-mobile"
                      checked={!selectedCategory}
                      onChange={() => selectCategory(null)}
                      className="w-4 h-4 text-[#C8102E] border-gray-300 focus:ring-[#C8102E]"
                    />
                    <span className="text-sm text-gray-700">
                      {language === 'uz' ? 'Barcha taqinchoqlar' : 'Все украшения'}
                    </span>
                  </label>
                  {categories.map((cat) => (
                    <label key={cat.id} className="flex items-center space-x-3 cursor-pointer">
                      <input
                        type="radio"
                        name="category-mobile"
                        checked={selectedCategory === cat.slug}
                        onChange={() => selectCategory(cat.slug)}
                        className="w-4 h-4 text-[#C8102E] border-gray-300 focus:ring-[#C8102E]"
                      />
                      <span className="text-sm text-gray-700">
                        {language === 'uz' ? (cat.name_uz || cat.name) : cat.name}
                      </span>
                    </label>
                  ))}
                </div>
              </div>

              <div>
                <h4 className="text-sm tracking-wider uppercase mb-4 text-gray-700">
                  {language === 'uz' ? 'Narx' : 'Цена'}
                </h4>
                <div className="space-y-3">
                  <label className="flex items-center space-x-3 cursor-pointer">
                    <input
                      type="radio"
                      name="price-mobile"
                      checked={priceRange[0] === 0 && priceRange[1] === 10000000}
                      onChange={() => selectPriceRange([0, 10000000])}
                      className="w-4 h-4 text-yellow-700 border-gray-300 focus:ring-yellow-700"
                    />
                    <span className="text-sm text-gray-700">
                      {language === 'uz' ? 'Barcha narxlar' : 'Все цены'}
                    </span>
                  </label>
                  <label className="flex items-center space-x-3 cursor-pointer">
                    <input
                      type="radio"
                      name="price-mobile"
                      checked={priceRange[0] === 0 && priceRange[1] === 250000}
                      onChange={() => selectPriceRange([0, 250000])}
                      className="w-4 h-4 text-yellow-700 border-gray-300 focus:ring-yellow-700"
                    />
                    <span className="text-sm text-gray-700">
                      {language === 'uz' ? '250 000 so\'mgacha' : 'До 250 000 сум'}
                    </span>
                  </label>
                  <label className="flex items-center space-x-3 cursor-pointer">
                    <input
                      type="radio"
                      name="price-mobile"
                      checked={priceRange[0] === 250000 && priceRange[1] === 500000}
                      onChange={() => selectPriceRange([250000, 500000])}
                      className="w-4 h-4 text-yellow-700 border-gray-300 focus:ring-yellow-700"
                    />
                    <span className="text-sm text-gray-700">
                      {language === 'uz' ? '250 000 - 500 000 so\'m' : '250 000 - 500 000 сум'}
                    </span>
                  </label>
                  <label className="flex items-center space-x-3 cursor-pointer">
                    <input
                      type="radio"
                      name="price-mobile"
                      checked={priceRange[0] === 500000 && priceRange[1] === 10000000}
                      onChange={() => selectPriceRange([500000, 10000000])}
                      className="w-4 h-4 text-yellow-700 border-gray-300 focus:ring-yellow-700"
                    />
                    <span className="text-sm text-gray-700">
                      {language === 'uz' ? '500 000 so\'mdan yuqori' : 'От 500 000 сум'}
                    </span>
                  </label>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Products Grid */}
        <div className="flex-1">
          <div className="mb-6 flex items-center justify-between">
            <p className="text-xs sm:text-sm text-gray-600">
              {language === 'uz' ? 'Topilgan taqinchoqlar: ' : 'Найдено украшений: '}
              <span className="font-semibold text-gray-900">{productCount}</span>
            </p>
          </div>

          {loading ? (
            <div className="flex justify-center items-center py-32">
              <Loader2 className="w-8 h-8 animate-spin text-[#C8102E]" />
            </div>
          ) : error ? (
            <div className="text-center py-16">
              <p className="text-red-500 mb-4">{error}</p>
              <button
                onClick={() => window.location.reload()}
                className="text-[#C8102E] underline"
              >
                Попробовать снова
              </button>
            </div>
          ) : filteredProducts.length > 0 ? (
            /* Responsive Grid: 2 cols on mobile (320-639px), 3 on tablet (640-1023px), 4 on desktop (1024px+) */
            <div className="grid grid-cols-2 sm:grid-cols-2 md:grid-cols-3 xl:grid-cols-4 gap-3 sm:gap-6">
              {filteredProducts.map(product => (
                <ProductCard key={product.id} product={product} />
              ))}
            </div>
          ) : (
            <div className="text-center py-16">
              <p className="text-gray-600">
                {language === 'uz' ? 'Hozircha mahsulotlar yo‘q.' : 'В этой категории пока нет товаров.'}
              </p>
            </div>
          )}

          {!loading && !error && (page > 1 || hasNextPage) && (
            <div className="mt-8 flex justify-center gap-3">
              {page > 1 && (
                <button
                  type="button"
                  onClick={() => setPage(currentPage => currentPage - 1)}
                  className="rounded-lg border border-gray-300 px-4 py-2 text-sm hover:border-gray-500"
                >
                  {language === 'uz' ? 'Oldingi' : 'Назад'}
                </button>
              )}
              {hasNextPage && (
                <button
                  type="button"
                  onClick={() => setPage(currentPage => currentPage + 1)}
                  className="rounded-lg border border-gray-300 px-4 py-2 text-sm hover:border-gray-500"
                >
                  {language === 'uz' ? 'Keyingi' : 'Далее'}
                </button>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
