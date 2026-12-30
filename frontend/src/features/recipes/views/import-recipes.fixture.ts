// Answer of POST /recipes/recipes/import/preview for the workbook of the approved frames (Importação 02
// to 04), copied from the local API on 2026-12-30: 4 productions and 8 dishes, fictitious.
import type { RecipeImportPreview, RecipeImportResult } from '../types'

export const PREVIEW: RecipeImportPreview = {
  file_hash: '975d439099fa0f148648156d8d2261b77c13ffe585b924d517b7366329a3ffc4',
  productions: [
    {
      id: 1,
      line: 5,
      name: 'Molho de Tomate Rústico',
      category: 'Bases, Molhos & Caldos',
      status: 'warning',
      items_count: 6,
      items: [
        {
          name: 'Tomate pelado',
          from_file: false,
          sheet_quantity: '9.000',
          sheet_unit: 'kg',
          unit: 'kg',
          gross_quantity: '9.000',
          net_quantity: '9.000',
          correction_factor: '1.00'
        },
        {
          name: 'Cebola',
          from_file: false,
          sheet_quantity: '1.200',
          sheet_unit: 'kg',
          unit: 'kg',
          gross_quantity: '1.200',
          net_quantity: '1.091',
          correction_factor: '1.10'
        },
        {
          name: 'Alho',
          from_file: false,
          sheet_quantity: '80.000',
          sheet_unit: 'g',
          unit: 'g',
          gross_quantity: '80.000',
          net_quantity: '72.727',
          correction_factor: '1.10'
        },
        {
          name: 'Azeite',
          from_file: false,
          sheet_quantity: '200.000',
          sheet_unit: 'ml',
          unit: 'ml',
          gross_quantity: '200.000',
          net_quantity: '200.000',
          correction_factor: '1.00'
        },
        {
          name: 'Manjericão',
          from_file: false,
          sheet_quantity: '60.000',
          sheet_unit: 'g',
          unit: 'g',
          gross_quantity: '60.000',
          net_quantity: '60.000',
          correction_factor: '1.00'
        },
        {
          name: 'Sal',
          from_file: false,
          sheet_quantity: '40.000',
          sheet_unit: 'g',
          unit: 'g',
          gross_quantity: '40.000',
          net_quantity: '40.000',
          correction_factor: '1.00'
        }
      ],
      uses: [],
      errors: [],
      blocked_by: [],
      warnings: [
        {
          sheet: 'Conservação',
          lines: [5],
          field: 'Prazo',
          message: 'Prazo vazio. Vale o padrão de Refrigerado, 3 dias.'
        }
      ],
      existing: null,
      yield_quantity: '8.000',
      control_unit: 'kg',
      portions: 40,
      shelf_lives: [
        {
          mode: 'Refrigerado',
          shelf_life: { value: 3, unit: 'days', hours: 72 },
          is_mode_default: true
        },
        {
          mode: 'Congelado',
          shelf_life: { value: 90, unit: 'days', hours: 2160 },
          is_mode_default: false
        }
      ],
      labor_cost: '25.00',
      losses_cost: '0.00',
      min_stock: '2.000',
      max_stock: '10.000'
    },
    {
      id: 2,
      line: 6,
      name: 'Molho Bolonhesa',
      category: 'Bases, Molhos & Caldos',
      status: 'ready',
      items_count: 4,
      items: [
        {
          name: 'Carne moída',
          from_file: false,
          sheet_quantity: '3.000',
          sheet_unit: 'kg',
          unit: 'kg',
          gross_quantity: '3.000',
          net_quantity: '3.000',
          correction_factor: '1.00'
        },
        {
          name: 'Molho de Tomate Rústico',
          from_file: true,
          sheet_quantity: '3.000',
          sheet_unit: 'kg',
          unit: 'kg',
          gross_quantity: '3.000',
          net_quantity: '3.000',
          correction_factor: '1.00'
        },
        {
          name: 'Cebola',
          from_file: false,
          sheet_quantity: '400.000',
          sheet_unit: 'g',
          unit: 'g',
          gross_quantity: '400.000',
          net_quantity: '363.636',
          correction_factor: '1.10'
        },
        {
          name: 'Vinho tinto',
          from_file: false,
          sheet_quantity: '300.000',
          sheet_unit: 'ml',
          unit: 'ml',
          gross_quantity: '300.000',
          net_quantity: '300.000',
          correction_factor: '1.00'
        }
      ],
      uses: [1],
      errors: [],
      blocked_by: [],
      warnings: [],
      existing: null,
      yield_quantity: '6.000',
      control_unit: 'kg',
      portions: 27,
      shelf_lives: [
        {
          mode: 'Refrigerado',
          shelf_life: { value: 3, unit: 'days', hours: 72 },
          is_mode_default: false
        },
        {
          mode: 'Congelado',
          shelf_life: { value: 60, unit: 'days', hours: 1440 },
          is_mode_default: false
        }
      ],
      labor_cost: '0.00',
      losses_cost: '0.00',
      min_stock: null,
      max_stock: null
    },
    {
      id: 3,
      line: 7,
      name: 'Massa Fresca de Ovos',
      category: 'Massas Frescas',
      status: 'ready',
      items_count: 4,
      items: [
        {
          name: 'Farinha de trigo',
          from_file: false,
          sheet_quantity: '2.500',
          sheet_unit: 'kg',
          unit: 'kg',
          gross_quantity: '2.500',
          net_quantity: '2.500',
          correction_factor: '1.00'
        },
        {
          name: 'Sêmola',
          from_file: false,
          sheet_quantity: '1.000',
          sheet_unit: 'kg',
          unit: 'kg',
          gross_quantity: '1.000',
          net_quantity: '1.000',
          correction_factor: '1.00'
        },
        {
          name: 'Ovo',
          from_file: false,
          sheet_quantity: '40.000',
          sheet_unit: 'un',
          unit: 'un',
          gross_quantity: '40.000',
          net_quantity: '40.000',
          correction_factor: '1.00'
        },
        {
          name: 'Sal',
          from_file: false,
          sheet_quantity: '30.000',
          sheet_unit: 'g',
          unit: 'g',
          gross_quantity: '30.000',
          net_quantity: '30.000',
          correction_factor: '1.00'
        }
      ],
      uses: [],
      errors: [],
      blocked_by: [],
      warnings: [],
      existing: null,
      yield_quantity: '5.000',
      control_unit: 'kg',
      portions: 28,
      shelf_lives: [
        {
          mode: 'Refrigerado',
          shelf_life: { value: 2, unit: 'days', hours: 48 },
          is_mode_default: false
        }
      ],
      labor_cost: '0.00',
      losses_cost: '0.00',
      min_stock: '1.000',
      max_stock: '6.000'
    },
    {
      id: 4,
      line: 8,
      name: 'Pesto Genovês',
      category: 'Molhos',
      status: 'error',
      items_count: 5,
      items: [
        {
          name: 'Manjericão',
          from_file: false,
          sheet_quantity: '600.000',
          sheet_unit: 'g',
          unit: 'g',
          gross_quantity: '600.000',
          net_quantity: '600.000',
          correction_factor: '1.00'
        },
        {
          name: 'Parmesão',
          from_file: false,
          sheet_quantity: '300.000',
          sheet_unit: 'g',
          unit: 'g',
          gross_quantity: '300.000',
          net_quantity: '300.000',
          correction_factor: '1.00'
        },
        {
          name: 'Azeite',
          from_file: false,
          sheet_quantity: '700.000',
          sheet_unit: 'ml',
          unit: 'ml',
          gross_quantity: '700.000',
          net_quantity: '700.000',
          correction_factor: '1.00'
        },
        {
          name: 'Alho',
          from_file: false,
          sheet_quantity: '30.000',
          sheet_unit: 'g',
          unit: 'g',
          gross_quantity: '30.000',
          net_quantity: '27.273',
          correction_factor: '1.10'
        }
      ],
      uses: [],
      errors: [
        {
          sheet: 'Produções',
          lines: [8],
          field: 'Categoria',
          message: '“Molhos” não existe no grupo Produção. Use “Bases, Molhos & Caldos” ou cadastre a categoria.'
        },
        {
          sheet: 'Ingredientes',
          lines: [20],
          field: 'Insumo ou produção',
          message: '“Pinoli” não está no Estoque nem nas produções deste arquivo.'
        },
        {
          sheet: 'Conservação',
          lines: [10],
          field: 'Prazo',
          message: 'Refrigerado aceita até 5 dias. A planilha tem 10 dias.'
        }
      ],
      blocked_by: [],
      warnings: [],
      existing: null,
      yield_quantity: '2.000',
      control_unit: 'kg',
      portions: 1,
      shelf_lives: [{ mode: 'Refrigerado', shelf_life: { value: 10, unit: 'days', hours: 240 }, is_mode_default: false }],
      labor_cost: '0.00',
      losses_cost: '0.00',
      min_stock: null,
      max_stock: null
    }
  ],
  dishes: [
    {
      id: 5,
      line: 5,
      name: 'Tagliatelle à Bolonhesa',
      category: 'Massas',
      status: 'ready',
      items_count: 3,
      items: [
        {
          name: 'Massa Fresca de Ovos',
          from_file: true,
          sheet_quantity: '0.180',
          sheet_unit: 'kg',
          unit: 'kg',
          gross_quantity: '0.180',
          net_quantity: '0.180',
          correction_factor: '1.00'
        },
        {
          name: 'Molho Bolonhesa',
          from_file: true,
          sheet_quantity: '0.220',
          sheet_unit: 'kg',
          unit: 'kg',
          gross_quantity: '0.220',
          net_quantity: '0.220',
          correction_factor: '1.00'
        },
        {
          name: 'Parmesão',
          from_file: false,
          sheet_quantity: '15.000',
          sheet_unit: 'g',
          unit: 'g',
          gross_quantity: '15.000',
          net_quantity: '15.000',
          correction_factor: '1.00'
        }
      ],
      uses: [3, 2],
      errors: [],
      blocked_by: [],
      warnings: [],
      existing: null,
      batch_dishes: 1,
      menu_price: '62.00',
      markup: '3.00',
      is_default_markup: false,
      labor_cost: { sheet: '0.00', value: '0.00' },
      additional_costs: { sheet: '0.00', value: '0.00' }
    },
    {
      id: 6,
      line: 6,
      name: 'Lasanha da Casa',
      category: 'Massas',
      status: 'warning',
      items_count: 4,
      items: [
        {
          name: 'Massa Fresca de Ovos',
          from_file: true,
          sheet_quantity: '1.200',
          sheet_unit: 'kg',
          unit: 'kg',
          gross_quantity: '0.150',
          net_quantity: '0.150',
          correction_factor: '1.00'
        },
        {
          name: 'Molho Bolonhesa',
          from_file: true,
          sheet_quantity: '2.000',
          sheet_unit: 'kg',
          unit: 'kg',
          gross_quantity: '0.250',
          net_quantity: '0.250',
          correction_factor: '1.00'
        },
        {
          name: 'Mussarela',
          from_file: false,
          sheet_quantity: '800.000',
          sheet_unit: 'g',
          unit: 'g',
          gross_quantity: '100.000',
          net_quantity: '100.000',
          correction_factor: '1.00'
        },
        {
          name: 'Parmesão',
          from_file: false,
          sheet_quantity: '200.000',
          sheet_unit: 'g',
          unit: 'g',
          gross_quantity: '25.000',
          net_quantity: '25.000',
          correction_factor: '1.00'
        }
      ],
      uses: [3, 2],
      errors: [],
      blocked_by: [],
      warnings: [
        {
          sheet: 'Pratos',
          lines: [6],
          field: 'Markup',
          message: 'Markup: está vazio. Vale o padrão do sistema, 2,80.'
        }
      ],
      existing: null,
      batch_dishes: 8,
      menu_price: '68.00',
      markup: '2.80',
      is_default_markup: true,
      labor_cost: { sheet: '40.00', value: '5.00' },
      additional_costs: { sheet: '16.00', value: '2.00' }
    },
    {
      id: 7,
      line: 7,
      name: 'Bruschetta de Tomate',
      category: 'Entradas',
      status: 'warning',
      items_count: 4,
      items: [
        {
          name: 'Pão italiano',
          from_file: false,
          sheet_quantity: '120.000',
          sheet_unit: 'g',
          unit: 'g',
          gross_quantity: '120.000',
          net_quantity: '120.000',
          correction_factor: '1.00'
        },
        {
          name: 'Tomate cereja',
          from_file: false,
          sheet_quantity: '90.000',
          sheet_unit: 'g',
          unit: 'g',
          gross_quantity: '90.000',
          net_quantity: '90.000',
          correction_factor: '1.00'
        },
        {
          name: 'Manjericão',
          from_file: false,
          sheet_quantity: '4.000',
          sheet_unit: 'g',
          unit: 'g',
          gross_quantity: '4.000',
          net_quantity: '4.000',
          correction_factor: '1.00'
        },
        {
          name: 'Azeite',
          from_file: false,
          sheet_quantity: '15.000',
          sheet_unit: 'ml',
          unit: 'ml',
          gross_quantity: '15.000',
          net_quantity: '15.000',
          correction_factor: '1.00'
        }
      ],
      uses: [],
      errors: [],
      blocked_by: [],
      warnings: [
        {
          sheet: 'Pratos',
          lines: [7],
          field: 'Markup',
          message: 'Markup: está vazio. Vale o padrão do sistema, 2,80.'
        },
        {
          sheet: 'Ingredientes',
          lines: [31],
          field: 'Insumo ou produção',
          message: 'Pão italiano não tem custo no Estoque. O custo do prato fica incompleto.'
        }
      ],
      existing: null,
      batch_dishes: 1,
      menu_price: '34.00',
      markup: '2.80',
      is_default_markup: true,
      labor_cost: { sheet: '0.00', value: '0.00' },
      additional_costs: { sheet: '0.00', value: '0.00' }
    },
    {
      id: 8,
      line: 8,
      name: 'Nhoque ao Pesto',
      category: 'Massas',
      status: 'error',
      items_count: 3,
      items: [
        {
          name: 'Batata',
          from_file: false,
          sheet_quantity: '300.000',
          sheet_unit: 'g',
          unit: 'g',
          gross_quantity: '300.000',
          net_quantity: '300.000',
          correction_factor: '1.00'
        },
        {
          name: 'Pesto Genovês',
          from_file: true,
          sheet_quantity: '80.000',
          sheet_unit: 'g',
          unit: 'g',
          gross_quantity: '80.000',
          net_quantity: '80.000',
          correction_factor: '1.00'
        },
        {
          name: 'Parmesão',
          from_file: false,
          sheet_quantity: '20.000',
          sheet_unit: 'g',
          unit: 'g',
          gross_quantity: '20.000',
          net_quantity: '20.000',
          correction_factor: '1.00'
        }
      ],
      uses: [4],
      errors: [],
      blocked_by: [
        { id: 4, name: 'Pesto Genovês', line: 36, error_count: 3 }
      ],
      warnings: [],
      existing: null,
      batch_dishes: 1,
      menu_price: '58.00',
      markup: '3.00',
      is_default_markup: false,
      labor_cost: { sheet: '0.00', value: '0.00' },
      additional_costs: { sheet: '0.00', value: '0.00' }
    },
    {
      id: 9,
      line: 9,
      name: 'Risoto de Funghi',
      category: 'Pratos Principais',
      status: 'error',
      items_count: 6,
      items: [
        {
          name: 'Manteiga',
          from_file: false,
          sheet_quantity: '40.000',
          sheet_unit: 'g',
          unit: 'g',
          gross_quantity: '40.000',
          net_quantity: '40.000',
          correction_factor: '1.00'
        },
        {
          name: 'Parmesão',
          from_file: false,
          sheet_quantity: '30.000',
          sheet_unit: 'g',
          unit: 'g',
          gross_quantity: '30.000',
          net_quantity: '30.000',
          correction_factor: '1.00'
        },
        {
          name: 'Vinho tinto',
          from_file: false,
          sheet_quantity: '50.000',
          sheet_unit: 'ml',
          unit: 'ml',
          gross_quantity: '50.000',
          net_quantity: '50.000',
          correction_factor: '1.00'
        }
      ],
      uses: [],
      errors: [
        {
          sheet: 'Ingredientes',
          lines: [38],
          field: 'Insumo ou produção',
          message: '“Funghi secchi” não está no Estoque nem nas produções deste arquivo.'
        },
        {
          sheet: 'Ingredientes',
          lines: [39],
          field: 'Quantidade bruta',
          message: '“1.500” foi digitado como texto e pode ser 1500 ou 1,5. Digite o número outra vez.'
        },
        {
          sheet: 'Ingredientes',
          lines: [40],
          field: 'Fator de correção',
          message: 'Bruta de 500 g com líquida de 435 g dá fator 1,15, mas a planilha tem 1,30. Deixe só um dos dois.'
        }
      ],
      blocked_by: [],
      warnings: [],
      existing: null,
      batch_dishes: 1,
      menu_price: '72.00',
      markup: '3.00',
      is_default_markup: false,
      labor_cost: { sheet: '0.00', value: '0.00' },
      additional_costs: { sheet: '0.00', value: '0.00' }
    },
    {
      id: 10,
      line: 10,
      name: 'Filé à Parmegiana',
      category: 'Pratos Principais',
      status: 'ready',
      items_count: 6,
      items: [
        {
          name: 'Filé mignon',
          from_file: false,
          sheet_quantity: '180.000',
          sheet_unit: 'g',
          unit: 'g',
          gross_quantity: '180.000',
          net_quantity: '180.000',
          correction_factor: '1.00'
        },
        {
          name: 'Molho de Tomate Rústico',
          from_file: true,
          sheet_quantity: '150.000',
          sheet_unit: 'g',
          unit: 'g',
          gross_quantity: '150.000',
          net_quantity: '150.000',
          correction_factor: '1.00'
        },
        {
          name: 'Mussarela',
          from_file: false,
          sheet_quantity: '80.000',
          sheet_unit: 'g',
          unit: 'g',
          gross_quantity: '80.000',
          net_quantity: '80.000',
          correction_factor: '1.00'
        },
        {
          name: 'Farinha de rosca',
          from_file: false,
          sheet_quantity: '40.000',
          sheet_unit: 'g',
          unit: 'g',
          gross_quantity: '40.000',
          net_quantity: '40.000',
          correction_factor: '1.00'
        },
        {
          name: 'Ovo',
          from_file: false,
          sheet_quantity: '1.000',
          sheet_unit: 'un',
          unit: 'un',
          gross_quantity: '1.000',
          net_quantity: '1.000',
          correction_factor: '1.00'
        },
        {
          name: 'Parmesão',
          from_file: false,
          sheet_quantity: '10.000',
          sheet_unit: 'g',
          unit: 'g',
          gross_quantity: '10.000',
          net_quantity: '10.000',
          correction_factor: '1.00'
        }
      ],
      uses: [1],
      errors: [],
      blocked_by: [],
      warnings: [],
      existing: null,
      batch_dishes: 1,
      menu_price: '74.00',
      markup: '3.00',
      is_default_markup: false,
      labor_cost: { sheet: '0.00', value: '0.00' },
      additional_costs: { sheet: '0.00', value: '0.00' }
    },
    {
      id: 11,
      line: 11,
      name: 'Carpaccio da Casa',
      category: 'Entradas',
      status: 'existing',
      items_count: 5,
      items: [
        {
          name: 'Filé mignon',
          from_file: false,
          sheet_quantity: '120.000',
          sheet_unit: 'g',
          unit: 'g',
          gross_quantity: '120.000',
          net_quantity: '120.000',
          correction_factor: '1.00'
        },
        {
          name: 'Rúcula',
          from_file: false,
          sheet_quantity: '20.000',
          sheet_unit: 'g',
          unit: 'g',
          gross_quantity: '20.000',
          net_quantity: '20.000',
          correction_factor: '1.00'
        },
        {
          name: 'Alcaparra',
          from_file: false,
          sheet_quantity: '5.000',
          sheet_unit: 'g',
          unit: 'g',
          gross_quantity: '5.000',
          net_quantity: '5.000',
          correction_factor: '1.00'
        },
        {
          name: 'Parmesão',
          from_file: false,
          sheet_quantity: '10.000',
          sheet_unit: 'g',
          unit: 'g',
          gross_quantity: '10.000',
          net_quantity: '10.000',
          correction_factor: '1.00'
        },
        {
          name: 'Limão',
          from_file: false,
          sheet_quantity: '20.000',
          sheet_unit: 'g',
          unit: 'g',
          gross_quantity: '20.000',
          net_quantity: '20.000',
          correction_factor: '1.00'
        }
      ],
      uses: [],
      errors: [],
      blocked_by: [],
      warnings: [],
      existing: { id: 'a0c1856f-4e41-42a6-b17e-bba692c79371', is_active: true },
      batch_dishes: 1,
      menu_price: '46.00',
      markup: '3.00',
      is_default_markup: false,
      labor_cost: { sheet: '0.00', value: '0.00' },
      additional_costs: { sheet: '0.00', value: '0.00' }
    },
    {
      id: 12,
      line: 12,
      name: 'Tiramisù',
      category: 'Sobremesas',
      status: 'ready',
      items_count: 6,
      items: [
        {
          name: 'Mascarpone',
          from_file: false,
          sheet_quantity: '1.000',
          sheet_unit: 'kg',
          unit: 'kg',
          gross_quantity: '0.100',
          net_quantity: '0.100',
          correction_factor: '1.00'
        },
        {
          name: 'Café',
          from_file: false,
          sheet_quantity: '500.000',
          sheet_unit: 'ml',
          unit: 'ml',
          gross_quantity: '50.000',
          net_quantity: '50.000',
          correction_factor: '1.00'
        },
        {
          name: 'Biscoito champagne',
          from_file: false,
          sheet_quantity: '400.000',
          sheet_unit: 'g',
          unit: 'g',
          gross_quantity: '40.000',
          net_quantity: '40.000',
          correction_factor: '1.00'
        },
        {
          name: 'Ovo',
          from_file: false,
          sheet_quantity: '6.000',
          sheet_unit: 'un',
          unit: 'un',
          gross_quantity: '0.600',
          net_quantity: '0.600',
          correction_factor: '1.00'
        },
        {
          name: 'Açúcar',
          from_file: false,
          sheet_quantity: '200.000',
          sheet_unit: 'g',
          unit: 'g',
          gross_quantity: '20.000',
          net_quantity: '20.000',
          correction_factor: '1.00'
        },
        {
          name: 'Cacau',
          from_file: false,
          sheet_quantity: '40.000',
          sheet_unit: 'g',
          unit: 'g',
          gross_quantity: '4.000',
          net_quantity: '4.000',
          correction_factor: '1.00'
        }
      ],
      uses: [],
      errors: [],
      blocked_by: [],
      warnings: [],
      existing: null,
      batch_dishes: 10,
      menu_price: '29.00',
      markup: '3.00',
      is_default_markup: false,
      labor_cost: { sheet: '0.00', value: '0.00' },
      additional_costs: { sheet: '0.00', value: '0.00' }
    }
  ],
  missing_items: [
    {
      name: 'Pinoli',
      recipes: ['Pesto Genovês'],
      lines: [20]
    },
    {
      name: 'Funghi secchi',
      recipes: ['Risoto de Funghi'],
      lines: [38]
    }
  ],
  unassigned: []
}

export const RESULT: RecipeImportResult = {
  productions_created: 3,
  dishes_created: 5,
  pending_limits: [
    { item_id: '0b0f6a0e-6d5c-4d0c-8a59-0d6f3b1a2c01', name: 'Molho Bolonhesa', missing_min: true, missing_max: true },
  ],
  pending_costs: [
    { item_id: '0b0f6a0e-6d5c-4d0c-8a59-0d6f3b1a2c02', name: 'Pão italiano', recipes: ['Bruschetta de Tomate'] },
  ],
}
