import re
import sqlite3

DB_FILE = "publications.db"

RAW_TEXT = r"""
[129] Sérgio M. Vilas-Boas, Isabella W. Cordova, João A. P. Coutinho, Olga Ferreira, Simão P. Pinho, "Solubility Studies of Monoterpenoids in Organic Solvents", 20th International Symposium on Solubility Phenomena, Bragança (online), Portugal, 2022. [AP]
[128] Isabella W. Cordova, Taofiq Oludemi, Vanessa Vieira, Eliana Pereira, Simão P. Pinho, Lillian Barros, João A. P. Coutinho, Olga Ferreira, "The Juglans Regia L. Leaves as Multifunctional Cosmeceutical Ingredients: Hydroethanolic versus Eutectic Solvents Extracts", International Symposium on Green Chemistry, La Rochelle, França, 2022. [AO]
[127] Gabriel Teixeira, Dinis. O. Abranches, Liliana P. Silva, Sérgio M. Vilas-Boas, Simão P. Pinho, Ana I. M. C. Lobo Ferreira, Luís M. N. B. F. Santos, Olga Ferreira, João A. P. Coutinho, "Liquefying Flavonoids with Terpenoids through DES Formation", International Symposium on Green Chemistry, La Rochelle, França, 2022. [AP]
[126] Isabela Sales, Tânia E. Sintra, Silvana Mattedi, Simão P. Pinho, Mara G. Freire, João A. P. Coutinho, "Improvement of Artemisinin using Ionic Liquids as Hydrotropes", 31st European Seminar on Applied Thermodynamics, Rueil Malmaison (on line), França, 2021. [A0]
[125] Mehriban Aliyeva, José R. B. Gomes, João A. P. Coutinho, Olga Ferreira, Simão P. Pinho, "Effect of Inorganic Salts on the Solubility of Amino Acids", THERMAM 2021 - 10th Rostocker International Conference: Technical Thermodynamics: Thermophysical Properties and Energy Systems, Rostock, Alemanha, 2021. [AO]
[124] Sérgio M. Vilas-Boas, G. Teixeira, F. R. Tentor, Mónia A. R. Martins, Juliana G. Sgorlon, João A.P. Coutinho, Olga Ferreira, Simão P. Pinho, "Imidazolium Chloride Ionic Liquids as Separation Agents for the Fractionation of Terpenoid Mixtures and other Relevant Separation Problems", 6th Iberoamerican Meeting on Ionic Liquids, Santiago, Chile, 2021. [AO]
[123] Sérgio M. Vilas-Boas, Mariana C. Costa, João A.P. Coutinho, Olga Ferreira, Simão P. Pinho, "Aqueous Solubility and Octanol-Water Partition Coefficients of Monoterpenoids", 19th International Symposium on Solubility Phenomena, Los Alamos (online), EUA, 2021. [AO]
[122] Sérgio M. Vilas-Boas, Rodrigo M.A. Silva, Ana I.M.C. Lobo Ferreira, Olga Ferreira, Luís M.N.B.F. Santos, João A. P. Coutinho, Simão P. Pinho, "Solid-Liquid Phase Diagram of Choline Chloride + Water", 19th International Symposium on Solubility Phenomena, Los Alamos (online), EUA, 2021. [AP]
[121] Bruna P. Soares, Dinis O. Abranches, Simão P. Pinho, João A. P. Coutinho, "Alkanediols as Efficient Hydrotropes to Enhance the Aqueous Solubility of Syringic Acid", 19th International Symposium on Solubility Phenomena, Los Alamos (online), EUA, 2021. [AP]
[120] Tatiana B. Schreiner, Giovana Colucci, Arantzazu Santamaria-Echart, Isabel P. Fernandes, Madalena M. Dias, Simão P. Pinho, Maria Filomena Barreiro, "Saponin-Rich Extracts Characterization and Evaluation as Natural Emulsifiers", 19th International Symposium on Solubility Phenomena, Los Alamos (online), EUA, 2021. [AP]
[119] Sérgio M. Vilas-Boas, Isabella W. Cordova, Kiki A. Kurnia, Heloísa S. Almeida, Priscilla S. Gaschi, João A. P. Coutinho, Simão P. Pinho, Olga Ferreira, "Partition Coefficients of Natural Phenolic Compounds in Biphasic Solvent Systems", 19th International Symposium on Solubility Phenomena, Los Alamos (online), EUA, 2021. [AO]
[118] Jordana Benfica, Dinis O. Abranches, Heloísa Almeida, Simão P. Pinho, Olga Ferreira, João A. P. Coutinho, "Solubility Enhancement of Poorly Water Soluble Compounds: Eutectic Solvents versus Ionic Liquids", 19th International Symposium on Solubility Phenomena, Los Alamos (online), EUA, 2021. [AP]
[117] Mehriban Aliyeva, José R. B. Gomes, João A. P. Coutinho, Olga Ferreira, Simão P. Pinho, "Amino Acids Solubility in Aqueous Salt Solutions: The Anion Effect in Ammonium Salts", 19th International Symposium on Solubility Phenomena, Los Alamos (on line), EUA, 2021. [AP]
[116] Heloísa S. Almeida, Tânia E. Sintra, João A. P. Coutinho, Simão P. Pinho, Olga Ferreira, "Solubility of Hesperetin or Benzoic Acid in Eutectic Solvents", XXV Encontro Galego-Português de Química, Santiago de Compostela, Espanha, 2019. [AP]
[115] Heloísa S. Almeida, Simão P. Pinho, Olga Ferreira, João A. P. Coutinho, "Solubility of Phenolic Compounds in Eutectic Solvents", 12th Asian Thermophysical Properties Conferences, Xi'an, China, 2019. [AP]
[114] Mehriban Aliyeva, Olga Ferreira, José R. B. Gomes, Simão P. Pinho, João A. P. Coutinho, "Ion Effects on the Solubility of Amino Acids", 12th Asian Thermophysical Properties Conferences, Xi'an, China, 2019. [AO]
[113] Bruna P. Soares, Dinis. O. Abranches, Tânia E. Sintra, Alejandro L. Duaso, José I. García, Elísabet Pires, Simão P. Pinho, João A. P. Coutinho, "Glycerol Derived Alkyl Ethers as Hydrotropes for Solubilization of Phenolic Acids", 12th Asian Thermophysical Properties Conferences, Xi'an, China, 2019. [AO]
[112] Mónia A. R. Martins, Sérgio M. Vilas-Boas, Olga Ferreira, Urszula Domańska, João A. P. Coutinho, Simão P. Pinho, "Activity Coefficients at Infinite Dilution on [BF4]-based Ionic Liquid Crystals", 12th Asian Thermophysical Properties Conferences, Xi'an, China, 2019. [AO]
[111] Dinis O. Abranches, Liliana P. Silva, Simão P. Pinho, João A. P. Coutinho, "Aromatic Deep Eutectic Solvents from Phenolic Compounds", 4th International Conference on Ionic Liquids in Separation and Purification Technology, Sitges, Espanha, 2019. [AP]
[110] Mónia A. R. Martins, Liliana P. Silva, Emanuel A. Crespo, Dinis O. Abranches, Simão P. Pinho, João A. P. Coutinho, "Terpene-based Hydrophobic Eutectic Mixtures: Approaches and Perspectives", 4th International Conference on Ionic Liquids in Separation and Purification Technology, Sitges, Espanha, 2019. [AP]
[109] Liliana P. Silva, Dinis O. Abranches, Marcos Larriba, Manuel Melle-Franco, José F. Palomar, Simão P. Pinho, João A. P. Coutinho, "Can Cholinium Chloride form Eutectic Solvents with Organic Chloride-based Salts?", 4th International Conference on Ionic Liquids in Separation and Purification Technology, Sitges, Espanha, 2019. [AP]
[108] Dinis O. Abranches, Liliana P. Silva, Mónia A. R. Martins, L. Fernandez, Simão P. Pinho, João A. P. Coutinho, "Can Cholinium Chloride form Eutectic Solvents with Organic Chloride-based Salts?", 4th International Conference on Ionic Liquids in Separation and Purification Technology, Sitges, Espanha, 2019. [AP]
[107] Mónia A. R. Martins, Liliana P. Silva, Dinis O. Abranches, Simão P. Pinho, João A. P. Coutinho, "Sustainable Hydrophobic Terpene-Terpene Eutectic Mixtures", 47th IUPAC World Chemistry Congress, Paris, França, 2019. [AO]
[106] Liliana P. Silva, Emanuel A. Crespo, Mark Bülow, Gabrielle Sadowski, Christoph Held, Simão P. Pinho, João A. P. Coutinho, "Modelling the Thermophysical Properties and Phase Equilibria of Deep Eutectic Solvents", 3rd International Congress of Chemical Engineering, Santander, Espanha, 2019. [AO]
[105] Dinis O. Abranches, João A. P. Coutinho, Liliana P. Silva, Luis Fernandez, Simão P. Pinho, "Can Cholinium Chloride be used to form Deep Eutectic Solvents with Organic Salts or Ionic Liquids", 3rd International Congress of Chemical Engineering, Santander, Espanha, 2019. [AP]
[104] Mónia A. R. Martins, João A. P. Coutinho, Liliana P. Silva, Dinis O. Abranches, Simão P. Pinho, "Sustainable Hydrophobic Terpene-Terpene Eutectic Mixtures", 3rd International Congress of Chemical Engineering, Santander, Espanha, 2019. [AP]
[103] Sérgio M. Vilas-Boas, Emanuel A. Crespo, Dinis O. Abranches, Olga Ferreira, João A. P. Coutinho, Simão P. Pinho, "Investigation on the Solubility and other Thermophysical Properties of Quaternary Ammonium Salts Aqueous Solutions", XXV Encontro Luso-Galego de Química, Santiago de Compostela, Espanha, 2019. [AO]
[102] Sérgio M. Vilas-Boas, Mónia A. R. Martins, Sabrina Rosini, Priscilla S. Gaschi, Urszula Domańska, Olga Ferreira, João A. P. Coutinho, Simão P. Pinho, "Activity Coefficients at Infinite Dilution of Water and Organic Compounds in Methylimidazolium-Based Ionic Liquids", XXV Encontro Luso-Galego de Química Química, Santiago de Compostela, Espanha, 2019. [AO]
[101] Mehriban Aliyeva, José R. B. Gomes, João A. P. Coutinho, Olga Ferreira, Simão P. Pinho, "The Solubility of Amino Acids in Aqueous Electrolyte Solutions.", XXV Encontro Luso-Galego de Química, Santiago de Compostela, Espanha, 2019. [AO]
[100] Mónia A. R. Martins, João A. P. Coutinho, Liliana P. Silva, Dinis O. Abranches, Simão P. Pinho, "Sustainable Hudrophobic Terpene-Terpene Eutectic Mixtures", 1st International Meeting on Deep Eutectic Solvents, Lisboa, Portugal, 2019. [AP]
[99] Sérgio M. Vilas-Boas, Emanuel A. Crespo, Olga Ferreira, João A. P. Coutinho, Simão P. Pinho, "Thermophysical Properties and Aqueous Solubility of Quaternary Ammonium Halides", 1st International Meeting on Deep Eutectic Solvents, Lisboa, Portugal, 2019. [AP]
[98] João H. F. Conceição, Mónia A. R. Martins, Simão P. Pinho, João A. P. Coutinho, "Thermal and Physical Properties tog Polyols-based Eutectic Mixtures", 1st International Meeting on Deep Eutectic Solvents, Lisboa, Portugal, 2019. [AP]
[97] Dinis O. Abranches, João A. P. Coutinho, Marcos Larriba, Liliana P. Silva, Manuel Melle-Franco, José F. Palomar, Simão P. Pinho, "Using COSMO-RS to design Choline Chloride Pharmaceutical Eutectic Solvents", 1st International Meeting on Deep Eutectic Solvents, Lisboa, Portugal, 2019. [AP]
[96] Liliana P. Silva, Emanuel A. Crespo, Mark Bülow, Gabrielle Sadowski, Christoph Held, Simão P. Pinho, João A. P. Coutinho, "The Role of Polyfunctionality in the Formation of [Ch]Cl-Carboxylic Acid-based DES", 1st International Meeting on Deep Eutectic Solvents, Lisboa, Portugal, 2019. [AP]
[95] Liliana P. Silva, Luis Fernandez, João Conceição, Mónia A. R. Martins, Adriel Sosa, Juan Ortega, Simão P. Pinho, João A. P. Coutinho, "Solid-Liquid Phase Diagrams of Sugar-Based Eutectic Systems and their Modeling using Using COSMO-RS", 1st International Meeting on Deep Eutectic Solvents, Lisboa, Portugal, 2019. [AP]
[94] Dinis O. Abranches, João A. P. Coutinho, Liliana P. Silva, Luis Fernandez, Simão P. Pinho, "Can Cholinium Chloride be used to form Deep Eutectic Solvents with Organic Salts or Ionic Liquids", 1st International Meeting on Deep Eutectic Solvents, Lisboa, Portugal, 2019. [AP]
[93] Dinis O. Abranches, Liliana P. Silva, Simão P. Pinho, João A. P. Coutinho, "Aromatic Deep Eutectic Solvents from Phenolic Compounds", 1st International Meeting on Deep Eutectic Solvents, Lisboa, Portugal, 2019. [AP]
[92] Nicolas Schaeffer, Mónia A. R. Martins, Catarina M. S. S. Neves, Simão P. Pinho, João A.P. Coutinho, "Hydrophobic Eutectic Systems as More Benign Hydrometallurgical Solvents", 1st International Meeting on Deep Eutectic Solvents, Lisboa, Portugal, 2019. [AP]
[91] Dinis O. Abranches, Marcos Larriba, Liliana P. Silva, Manuel Melle-Franco, José F. Palomar, Simão P. Pinho, João A. P. Coutinho, "Using COSMO-RS to Design Choline Chloride Pharmaceutical Eutectic Solvents?", Thermodynamics 2019, Huelva, Espanha, 2019. [AP]
[90] Dinis O. Abranches, Liliana P. Silva, Simão P. Pinho, João A. P. Coutinho, "Aromatic Deep Eutectic Solvents from Phenolic Compounds", Thermodynamics 2019, Huelva, Espanha, 2019. [AP]
[89] Dinis O. Abranches, Liliana P. Silva, Mónia A. R. Martins, Luis Fernandez, Simão P. Pinho, João A. P. Coutinho, "Can Cholinium Chloride form Eutectic Solvents with Organic Chloride-based Salts?", Thermodynamics 2019, Huelva, Espanha, 2019. [AO]
[88] Mónia A. R. Martins, Simão P. Pinho, João A. P. Coutinho, "EFCE Excellent Award in Thermodynamics and Transport Properties 2019", Thermodynamics 2019, Huelva, Espanha, 2019. [AO]
[87] Mónia A. R. Martins, Liliana P. Silva, Dinis O. Abranches, Simão P. Pinho, João A. P. Coutinho, "Sustainable Hydrophobic Terpene-Terpene Eutectic Mixtures", International Symposium on Green Chemistry, La Rochelle, França, 2019. [AO]
[86] Mónia A. R. Martins, João A. P. Coutinho, Simão P. Pinho, "Solid-Liquid Equilibria of Eutectic and Deep Eutectic Mixtures", International Symposium on Green Chemistry, La Rochelle, França, 2019. [AO]
[85] Isabela Sales, Pedro Costa, Tânia E. Sintra, Sónia P. M. Ventura, Silvana Mattedi, Simão P. Pinho, Mara G. Freire, João A. P. Coutinho, "Enhancing Artemisinin Solubility in Aqueous Solutions: Searching for of Ionic Liquids Hydrotropes", International Symposium on Green Chemistry, La Rochelle, França, 2019. [AP]
[84] Bruna P. Soares, Tânia E. Sintra, Alejandro Leal Duaso, José.I. García, Elísabet Pires, Simão P. Pinho, João A. P. Coutinho, "Aqueous Solutions of Glycerol derived Alkyl Ethers: the Study of Hydrotropes in the Solubilization of Hydrophobic Compounds", International Symposium on Green Chemistry, La Rochelle, França, 2019. [AP]
[83] Isabela Sales, Jarlon Costa, Simão P. Pinho, Silvana Mattedi, "Phase Behavior of PEG-based Liquid-Liquid Equilibrium in the Presence of Cholinium-based Ionic Líquids as Adjuvant", 11th Iberoamerican Conference on Phase Equilibria and Fluid Properties for Process Design, Córdoba, Argentina, 2018. [AP]
[82] Mónia A. R. Martins, Simão P. Pinho, João A. P. Coutinho, "Insights into the Nature of Eutectic and Deep Eutectic Mixtures", 11st Iberoamerican Conference on Phase Equilibria and Fluid Properties for Process Design, Córdoba, Argentina, 2018. [AP]
[81] Vanessa Vieira, Sérgio M. Vilas-Boas, Rebeca S. Alves, João A. P. Coutinho, Simão P. Pinho, Olga Ferreira, "Thermodynamic Modelling of Binary Mixtures containing Naturally Occurring Phenolic Acids", XXIV Encontro Luso-Galego de Química, Porto, Portugal, 2018. [AO]
[80] Dinis O. Abranches, Marcos Larriba, Liliana P. Silva, Manuel Melle-Franco, José F. Palomar, Simão P. Pinho, João A. P. Coutinho, "Using COSMO-RS to Design Choline Chloride-based Eutectic Solvents", 13th International Chemical and Biological Engineering Conference, Aveiro, Portugal, 2018. [AP]
[79] Liliana P. Silva, Luis Fernandez, João Conceição, Mónia A. R. Martins, Adriel Sosa, Juan Ortega, Simão P. Pinho, João A. P. Coutinho, "Sugar-based NADES: A Study based on Experimental Measurements of Solid-Liquid Phase Diagrams and their Modelling using COSMO-RS", 13th International Chemical and Biological Engineering Conference, Aveiro, Portugal, 2018. [AP]
[78] Mónia A. R. Martins, Liliana P. Silva, João A. P. Coutinho, Simão P. Pinho, "Hydrophobic Monoterpenes: Myth or Reality?", 13th International Chemical and Biological Engineering Conference, Aveiro, Portugal, 2018. [AP]
[77] Sérgio M. Vilas-Boas, Rebeca S. Alves, Simão P. Pinho, Olga Ferreira, "Studies on the Solubility of Syringic, Vanillic and Veratric Acids in Water and Organic Solvents", 13th International Chemical and Biological Engineering Conference, Aveiro, Portugal, 2018. [AP]
[76] Tatiana La Banca Schreiner, Madalena M. Dias, Simão P. Pinho, Maria Filomena Barreiro, "Emulsions preparation based on Ternary Phase Diagrams: Comparative Study using Two Oils (Miglyol and Sweet Almond) with Two Distinct Surfactants (Tween 80 and Saponin)", 13th International Chemical and Biological Engineering Conference, Aveiro, Portugal, 2018. [AP]
[75] Mónia A. R. Martins, Emanuel A. Crespo, Paula A. V. Pontes, Liliana P. Silva, Mark Bülow, Guilherme J. Máximo, Eduardo C. Batista, Christoph Held, Simão P. Pinho, João A. P. Coutinho, "Tunable Hydrophobic Eutectic Solvents Based on Terpenes and Monocarboxylic Acids", 13th International Chemical and Biological Engineering Conference, Aveiro, Portugal, 2018. [AP]
[74] Mónia A. R. Martins, Nicolas Schaeffer, Catarina M. S. S. Neves, Simão P. Pinho, João A.P. Coutinho, "Sustainable Hydrophobic Terpene-Based Eutectic Solvents for the Extraction and Separation of Metals", 8th IUPAC International Conference on Green Chemistry, Bangkok, Tailândia, 2018. [AO]
[73] Bruna P. Soares, Bernd Schröder, Priscilla G. Leite, Simão P. Pinho, Olga Ferreira, "Aqueous Solubilities of Five Pesticides: Experimental Data and COSMO-RS Predictions", 18th International Symposium on Solubility Phenomena, Tours, França, 2018. [AP]
[72] Mónia A. R. Martins, Liliana P. Silva, João A. P. Coutinho, Simão P. Pinho, "Hydrophobic Monoterpenes: Reality or Myth?", 18th International Symposium on Solubility Phenomena, Tours, França, 2018. [AO]
[71] Mónia A. R. Martins, Simão P. Pinho, João A. P. Coutinho, "Insights into the Nature of Eutectic and Deep Eutectic Mixtures", 18th International Symposium on Solubility Phenomena, Tours, França, 2018. [AO]
[70] Sérgio Vilas-Boas, Paula Brandão, Mónia A. R. Martins, Liliana P. Silva, Luciano Fernandes, Olga Ferreira, Simão P. Pinho, "Solid Phase Studies and Solubility of Isomeric Phenolic Acids in Water and Organic Solvents", 18th International Symposium on Solubility Phenomena, Tours, França, 2018. [AO]
[69] Yoselin S. Santos, G. Pérez-Sánchez, Olga Ferreira, J. A. P. Coutinho, J. R. B. Gomes, Simão P. Pinho, "Experimental and Molecular Dynamic Studies on the Solubility of Glycine Derivatives in Aqueous Solution", 18th International Symposium on Solubility Phenomena, Tours, França, 2018. [AO]
[68] Mónia A. R. Martins, Emanuel A. Crespo, Paula A. V. Pontes; Liliana P. Silva, Mark Bülow, Guilherme J. Máximo, Eduardo C. Batista, Christoph Held, Simão P. Pinho, João A. P. Coutinho, "Tunable Hydrophobic Eutectic Solvents Based on Terpenes and Monocarboxylic Acids", International Conference on Green Methods for Separation, Purification and Nanomaterial Synthesis, Bengaluru, India, 2018. [AP]
[67] Mónia A. R. Martins, Emanuel A. Crespo, Liliana P. Silva, Simão P. Pinho, João A. P. Coutinho, "Melting Properties of Eutectic Solvents containing Quaternary Ammonium Salts", 21st European Conference on Thermophysical Properties, Graz, Áustria, 2017. [AO]
[66] Mehriban Aliyeva, Mouad Arrad, João A. P. Coutinho, Simão P. Pinho, "Water Activity Measurement and Thermodynamic Modelling of Aqueous Solutions of Manganese Nitrate", 21st European Conference on Thermophysical Properties, Graz, Áustria, 2017. [AP]
[65] Emanuel A. Crespo, Liliana P. Silva, Mónia A. R. Martins, Catarina M. S. S. Neves, Simão P. Pinho, Gabrielle Sadowski, João A. P. Coutinho, Christoph Held, "PC-SAFT Modelling of Solid-Liquid Equilibrium of Deep Eutectic Solvents", Thermodynamics 2017, Edinburgh, Escócia, 2017. [AO]
[64] Mónia A. R. Martins, Paula V. A. Pontes, Emanuel A. Crespo, Guilherme J. Máximo, Simão P. Pinho, Christoph Held, João A. P. Coutinho, "Thermodynamic Study of Hydrophobic Eutectic Solvents based on Terpenes", 254th American Chemical Society Annual Meeting, Washington, EUA, 2017. [AO]
[63] Luis Fernandez, Liliana P. Silva, Mónia A. R. Martins, Olga Ferreira, Juan Ortega, Simão P. Pinho, João A. P. Coutinho, "Exploring UNIFAC for Estimating Deep Eutectic Solvents Phase Diagrams in Systems Containing Choline Chloride", 5th Iberoamerican Meeting on Ionic Liquids, Santos, Brasil, 2017. [AO]
[62] Paula V. A. Pontes, Mónia A. R. Martins, Guilherme J. Maximo, Simão P. Pinho, João A. P. Coutinho, António J. A. Meirelles, Eduardo A. C. Batista, "Potential of Binary Mixtures of Hydrophobic Ionic Liquids and Fatty Compounds to form Deep Eutectic Solvents", 5th Iberoamerican Meeting on Ionic Liquids, Santos, Brasil, 2017. [AO]
[61] Mónia A. R. Martins, Paula V. A. Pontes, Liliana P. Silva, Guilherme J. Máximo, Eduardo A. C. Batista, Simão P. Pinho, João A. P. Coutinho, "Tunable Hydrophobic Deep Eutectic Solvents based on Terpenes", XXII Encontro Luso-Galego de Química, Bragança, Portugal, 2016. [AO]
[60] Bruna P. Soares, Olga Ferreira, Simão P. Pinho, "Solubility Studies of trans-Cinnamic Acid in Mixed Solvents", XXII Encontro Luso-Galego de Química, Bragança, Portugal, 2016. [AP]
[59] Liliana P. Silva, Mónia A.R. Martins, Olga Ferreira, Bernd Schröder, Simão P. Pinho, João A.P. Coutinho, "Water Solubility of Terpenes and Terpenoids", XXII Encontro Luso-Galego de Química, Bragança, Portugal, 2016. [AO]
[58] Mónia A. R. Martins, Paula V. A. Pontes, Guilherme J. Máximo, Simão P. Pinho, Eduardo A. C. Batista, Antonio J. A. Meirelles, João A. P. Coutinho, "Tunable Hydrophobic Deep Eutectic Solvents based on Terpenes", 8th Green Solvents Conference, Kiel, Alemanha, 2016. [AP]
[57] Mónia A. R. Martins, Liliana P. Silva, Paula V. A. Pontes, Guilherme J. Máximo, Olga Ferreira, Simão P. Pinho, Eduardo A. C. Batista, António J. A. Meirelles, João A. P. Coutinho, "Quaternary Ammonium-based Deep Eutectic Solvents", 8th Green Solvents Conference, Kiel, Alemanha, 2016. [AP]
[56] Mónia A. R. Martins, Luís Fernández, Liliana P. Silva, Olga Ferreira, Juan Ortega, Simão P. Pinho, João A. P. Coutinho, "Quaternary Ammonium-based Deep Eutectic Solvents", 17th International Symposium on Solubility Phenomena, Genebra, Suiça, 2016. [AO]
[55] Mónia A.R. Martins, Liliana P. Silva, Olga Ferreira, Bernd Schröder, Simão P. Pinho, João A.P. Coutinho, "Water Solubility of Terpenes and Terpenoids", 17th International Symposium on Solubility Phenomena, Genebra, Suiça, 2016. [AP]
[54] Mónia A. R. Martins, Liliana Silva, Vanessa Vieira, Olga Ferreira, Simão P. Pinho, João A. P. Coutinho, "Phase diagrams of Choline-based Deep Eutectic Solvents", 26th EUCHEM Conference on Molten Salts and Ionic Liquids, Viena, Austria, 2016. [AP]
[53] Mónia A. R. Martins, Mariana B. Oliveira, Simão P. Pinho, Urszula Domańska, João A. P. Coutinho, "Critical Properties of Terpenes and Terpenoids", JEEP 2016 42st Conference on Phase Equilibria, Paris, França, 2016. [AP]
[52] Mónia A. R. Martins, Liliana Silva, Vanessa Vieira, Olga Ferreira, Simão P. Pinho, João A. P. Coutinho, "Phase Diagrams of Choline-Based Deep Eutectic Solvents", JEEP 2016 42st Conference on Phase Equilibria, Paris, França, 2016. [AP]
[51] Mónia A. R. Martins, Urszula Domańska, Simão P. Pinho, João A. P. Coutinho, "Ionic Liquids as Extractive Solvents of Terpenes and Terpenoids", COST Workshop of WG 2 and 3: Ionic liquids at interfaces, Belek, Turquia, 2015. [AO]
[50] Mónia A. R. Martins, Urszula Domańska, Bernd Schröder, Simão P. Pinho, João A. P. Coutinho, "Ionic Liquids as Extractive Solvents of Terpenes and Terpenoids", 4th Iberoamerican Meeting on Ionic Liquids, Madrid, Espanha, 2015. [AO]
[49] Olga Ferreira, Yoselyn S. Santos, Ana M. Marafona, Mónica P. Gonçalves, Simão P. Pinho, "The Salt Effect on the Solubility of Glycylglycine and N-Acetyl-Glycine", X EQUIFASE, Alicante, Espanha, 2015. [AP]
[48] Mónia A. R. Martins, Urszula Domańska, Bernd Schröder, Simão P. Pinho, João A. P. Coutinho, "Ionic Liquids as Extractive Solvents of Terpenes and Terpenoids", JEEP 2015 41st Conference on Phase Equilibria, Coimbra, Portugal, 2015. [AP]
[47] Mónia A. R. Martins, Bernd Schröder, Simão P. Pinho, João A. P. Coutinho, "Water Solubility of N-(diethylaminothiocarbonyl)benzimido Derivatives", JEEP 2015 41st Conference on Phase Equilibria, Coimbra, Portugal, 2015. [AP]
[46] Matheus R. Souza, Simão P. Pinho, Paulo R. B. Guimarães, Regina F. Vianna, "Acrylonitrile Recovery System by Extractive Distillation: Simulation and Optimization", JEEP 2015 41st Conference on Phase Equilibria, Coimbra, Portugal, 2015. [AP]
[45] Isabela Sales, Dheiver Santos, Bianca Santos, Simão P. Pinho, Silvana Mattedi, "Density, Viscosity and Speed of Sound of Aqueous Mixtures of 2-Hydroxyethylammonium based Ionic Liquids", 28th European Symposium on Applied Thermodynamics, Athens, Grécia, 2015. [AP]
[44] Kiki A. Kurnia, Simão P. Pinho, João A. P. Coutinho, "Understanding Aqueous Solutions of Ionic Liquid Mixtures: A Step Towards the Design of Ionic Liquids Formulations", 19th Symposium on Thermophysical Properties, Boulder, EUA, 2015. [AO]
[43] Mónia A. R. Martins, Bernd Schröder, Simão P. Pinho, João A. P. Coutinho, "Water Solubility of Thiourea-Based Aromatic Compounds", 34th International Conference on Solution Chemistry, Praga, República Checa, 2015. [AO]
[42] Mónia A. R. Martins, Urszula Domańska, Simão P. Pinho, João A. P. Coutinho, "Ionic Liquids as Extractive Agents of Terpenes and Terpenoids", 34th International Conference on Solution Chemistry, Praga, República Checa, 2015. [AP]
[41] Mónia A. R. Martins, Urszula Domańska, Bernd Schröder, Simão P. Pinho, João A. P. Coutinho, "Measurements of Activity Coefficients at Infinite Dilution for Terpenes, Terpenoids and Water in Ionic Liquids", 12th International Chemical and Biological Engineering Conference, Porto, Portugal, 2014. [AP]
[40] Mónia A. R. Martins, Catarina M. S. S. Neves, Kiki A. Kurnia, Luís M. N. B. F. Santos, Mara G. Freire, Simão P. Pinho, João A. P. Coutinho, "Alkylimidazolium Based Ionic Liquids: Mutual Solubilities and Thermophysical Properties", 12th International Chemical and Biological Engineering Conference, Porto, Portugal, 2014. [AP]
[39] Carolina C. Mota, Olga Ferreira, Simão P. Pinho, "Partial Molar Volumes of Glycine and L-Alanine in Aqueous MgSO4 Solutions between 278.15 and 308.15 K", Proc. 12th International Chemical and Biological Engineering Conference, Porto, Portugal, 2014. [AP]
[38] Kiki A. Kurnia, Simão P. Pinho, João A. P. Coutinho, "Designing Ionic Liquids for Absorptive Cooling: Experimental and Computational Approach", 20th European Conference on Thermophysical Properties, Porto, Portugal, 2014. [AO]
[37] Mónia A. R. Martins, Urszula Domańska, Bernd Schröder, Simão P. Pinho, João A. P. Coutinho, "Activity Coefficients at Infinite Dilution of Terpenes, Terpenoids and Water in Imidazolium-based Ionic Liquids", 20th European Conference on Thermophysical Properties, Porto, Portugal, 2014. [AO]
[36] Mónia A. R. Martins, Catarina M. S. S. Neves, Kiki A. Kurnia, Luís M. N. B. F. Santos, Mara G. Freire, Simão P. Pinho, João A. P. Coutinho, "Thermophysical Properties and Mutual Solubilities between Water and [Imidazolium-based] [NTf2] Hydrophobic Ionic Liquids", 20th European Conference on Thermophysical Properties, Porto, Portugal, 2014. [AP]
[35] Imran Khan, Mohamed Taha, Ana M. Fernandes, Simão P. Pinho, João A. P. Coutinho, "The Effect of the Cation on the Interactions between Methyl Imidazolium Chloride Ionic Liquids and Water", 20th European Conference on Thermophysical Properties, Porto, Portugal, 2014. [AP]
[34] Cátia S. R. Sousa, Luciana I. N. Tomé, Olga Ferreira, Simão. P. Pinho, João A. P. Coutinho, "The Cation Effect on the Solubility of Amino Acids: Experimental and Molecular Dynamics Simulations Contributions", 20th European Conference on Thermophysical Properties, Porto, Portugal, 2014. [AO]
[33] Filipa M. Casimiro, Dânia S. M. Constantino, Carla S. M. Pereira, Olga Ferreira, Alírio E. Rodrigues, Simão. P. Pinho, "Vapour-Liquid Equilibrium for Binary Mixtures containing Isopropyl Acetate and Alkanols", 20th European Conference on Thermophysical Properties, Porto, Portugal, 2014. [AP]
[32] Mariana M. Barbosa, Cláudia F. Lemons, Maria F. Barreiro, Simão P. Pinho, "Solvent Effects on the Álcool and Indulin-AT Solubility Magnitude", International Conference on Chemical Thermodynamics, Durban, África do Sul, 2014. [AP]
[31] Mónia A. R. Martins, Catarina M. S. S. Neves, Kiki A. Kurnia, Luís M. N. B. F. Santos, Mara G. Freire, Simão P. Pinho, João A. P. Coutinho, "Mutual Solubilities and Thermophysical Properties of Water-Saturated [Imidazolium-based] [NTf2] Ionic Liquids", International Conference on Chemical Thermodynamics, Durban, África do Sul, 2014. [AO]
[30] Marta L. S. Batista, Simão P. Pinho, José R. B. Gomes, João A. P. Coutinho, "Computational Study of the CN-based ILs' Capacity to Establish Hydrogen Bonds in Aqueous Solution", 2nd International Conference on Ionic Liquids in Separation and Purification Technology, Toronto, Canadá, 2014. [AP]
[29] Mónia A. R. Martins, Urszula Domańska, Bernd Schröder, Simão P. Pinho, João A. P. Coutinho, "Infinite Dilution Activity Coefficients of Terpenes and Terpenoids in Ionic Liquids", Conference on Molten Salts and Ionic Liquids, Tallin, Estónia, 2014. [AP]
[28] Mónia A. R. Martins, Catarina M. S. S. Neves, Kiki A. Kurnia, Luís M. N. B. F. Santos, Mara G. Freire, Simão P. Pinho, João A. P. Coutinho, "Mutual Solubilities and Thermophysical Properties of [NTF2]-based Ionic Liquids", Conference on Molten Salts and Ionic Liquids, Tallin, Estónia, 2014. [AP]
[27] Mariana M. Barbosa, Cláudia F. Lemons, Maria F. Barreiro, Simão P. Pinho, "Solubility Studies of Alcell and Infulin-AT Lignins in Pure Solvents", 13th European Workshop on Lignocellulosic and Pulp, Sevilha, Espanha, 2014. [AP]
[26] Olga Ferreira, Carina Silva, Simão P. Pinho, "Effect of KCl and (NH4)2SO4 on the Solubility of Four Amino Acids in Water at 298.15 K", Thermodynamics 2013, Manchester, Reino Unido, 2013. [AP]
[25] Olga Ferreira, Ema Javornik, Simão P. Pinho, "Partial Molar Volumes of Amino Acids in Aqueous Solutions of Magnesium Chloride", Thermodynamics 2013, Manchester, Reino Unido, 2013. [AP]
[24] Marta L. S. Batista, Simão P. Pinho, José R. B. Gomes, João A. P. Coutinho, "Study of the Interactions within Binary Systems of CN-containing Ionic Liquids with Water and Ethanol through Molecular Dynamics Simulations", 246th ACS National Meeting, Indianapolis, EUA, 2013. [AP]
[23] Luciana I. N. Tomé, Simão P. Pinho, Miguel Jorge, José R. B. Gomes, João A. P. Coutinho, "Experimental and Molecular Dynamics Simulation Studies on the Solubility of Amino Acids in Aqueous Electrolyte Solutions", 15th International Symposium on Solubility Phenomena, Xining, China, 2012. [AP]
[22] Mónia A. Martins, P. C. Mota, Olga Ferreira, Lubomír Hnědkovský, Simão P. Pinho, Ivan Cibulka, "Partial Molar Volumes of Amino Acids in Aqueous Solutions Containing Ammonium Sulfate", 15th International Symposium on Solubility Phenomena, Xining, China, 2012. [AP]
[21] Luciana I. N. Tomé, Simão P. Pinho, Miguel Jorge, José R. B. Gomes, João A. P. Coutinho, "The Cation Effect on the Aqueous Solubility of Amino Acids in the Presence of Salts: Experimental and Molecular Dynamics Simulation Studies", INMOTHER 2012: Industrial Use of Molecular Thermodynamics Meeting, Lyon, França, 2012. [AP]
[20] Olga Ferreira, Simão P. Pinho, "Solubility of Flavonoids in Pure and Mixed Solvents", Thermodynamics 2011, Atenas, Grécia, 2011. [AP]
[19] Carla S. M. Pereira, Simão P. Pinho, Viviana M. T. M. Silva, Alírio E. Rodrigues, "Process Intensification for the Ethyl Lactate Synthesis: Integrated Pervaporation Adsorptive Reactor", 11th International Chemical and Biological Engineering Conference, Lisboa, Portugal, 2011. [AO]
[18] Fátima L. Mota, António J. Queimada, Simão P. Pinho, Eugénia A. Macedo, "Solubility of Drug-Like Molecules in Pure, Mixed and Supercritical Solvent Systems with the CPA EoS", 25th European Symposium on Applied Thermodynamics, São Petersburgo, Russia, 2011. [AO]
[17] António J. Queimada, Fátima L. Mota, Simão P. Pinho, Eugénia A. Macedo, "CPA EoS Modeling of Multifunctional Associating Fluids", SAFT 2010, 20 Years of the SAFT Equation: Recent Advances and Challenges, Barcelona, Espanha, 2010. [AP]
[16] Olga Ferreira, Simão P. Pinho, "Solubility of Nutraceuticals in Pure and Mixed Solvents", 3rd International Symposium on Biothermodynamics, Bolonha, Itália, 2010. [AO]
[15] Fátima L. Mota, António J. Queimada, Simão P. Pinho, Eugénia A. Macedo, "Comparing Approaches for Drug-Like Molecules Solubility Calculations", 3rd International Symposium on Biothermodynamics, Bolonha, Itália, 2010. [AP]
[14] António J. Queimada, Fátima L. Mota, Simão P. Pinho, Eugénia A. Macedo, "High-pressure Modeling of Multifunctional Associating Molecules with the CPA EoS", 12th International Conference on Fluid Properties & Phase Equilibria for Chemical Process Design, Suzhou, China, 2010. [AP]
[13] Fátima L. Mota, António J. Queimada, Simão P. Pinho, Eugénia A. Macedo, "Thermodynamic Modelling of Drug-Like Molecules", 12th International Conference on Fluid Properties & Phase Equilibria for Chemical Process Design, Suzhou, China, 2010. [AP]
[12] António J. Queimada, Filipe J. N. Direito, Fátima L. Mota, Simão P. Pinho, Eugénia A. Macedo, "Phase Equilibria of Phenolic Compounds in Aqueous, Organic and Supercritical Solvents", 9º Encontro Nacional de Química Física e 1st Iberian Meeting on Ionic Liquids, Aveiro, Portugal, 2009. [AO]
[11] Fátima L. Mota, António J. Queimada, Simão P. Pinho, Eugénia A. Macedo, "Solubilities of Some Pharmaceutical Compounds in Pure Solvents", 18th European Conference on Thermophysical Properties, Pau, França, 2008. [AP]
[10] Fátima L. Mota, António J. Queimada, Simão P. Pinho, Eugénia A. Macedo, "Phase Equilibria of Multifunctional Associating Molecules: Measurements and modelling on Hydroxybenzoic and Phenilpropenoic Acids", 18th European Conference on Thermophysical Properties, Pau, França, 2008. [AO]
[9] Fátima L. Mota, Simão P. Pinho, António J. Queimada, Eugénia A. Macedo, "Solubility of Multifunctional Associating Molecules: Measurements and CPA EoS Modelling", 20th International Conference on Chemical Thermodynamics, Varsóvia, Polónia, 2008. [AO]
[8] Simão P. Pinho, "Water Activity in Aqueous Amino Acid Solutions, with and without KCl, at 298.15 K", Thermodynamics 2007, Rueil Malmaison, França, 2007. [AP]
[7] Luísa A. Ferreira, Eugénia A. Macedo, Simão P. Pinho, "Experimental Measurement and Modeling of the Solubility of Amino Acids in Aqueous Solutions Containing Electrolytes", 21st European Symposium on Applied Thermodynamics, Jurata, Polónia, 2005. [AO]
[6] Luísa A. Ferreira, Eugénia A. Macedo, Simão P. Pinho, "Electrolyte Effect on the Solubility of Amino Acids in Aqueous Solutions", 11th International Symposium on Solubility Phenomena, Aveiro, Portugal, 2004. [AO]
[5] Olga Ferreira, Simão P. Pinho, Eugénia A. Macedo, "Modeling of Phase Equilibria of Amino Acids Mixtures using the A-UNIFAC Model", 11th International Symposium on Solubility Phenomena, Aveiro, Portugal, 2004. [AP]
[4] Simão P. Pinho, Eugénia A. Macedo, "Solubility of Salts in Mixed Solvents: Experimental Data and Modeling", 17th European Seminar on Applied Thermodynamics, Vilamoura, Portugal, 1999. [AP]
[3] Simão P. Pinho, Eugénia A. Macedo, "Representation of Salt Solubility in Mixed Solvents: A Comparison of Thermodynamic Models", 7th International Conference on Fluid Properties & Phase Equilibria for Chemical Process Design, Snowmass, EUA, 1995. [AP]
[2] Simão P. Pinho, Eugénia A. Macedo, "Solid-Liquid Equilibrium of Salts in Mixed Solvents", 14th European Seminar on Applied Thermodynamics, Atenas, Grécia, 1994. [AO]
[1] Eugénia A. Macedo, Simão P. Pinho, Carlos M. Silva, "Solubility of Amino Acids by Group-Contribution Method", 13th European Seminar on Applied Thermodynamics, Carry-Le-Rouet, França, 1993. [AO]
"""

RAW_TEXT_NATIONAL = r"""
[23] Aline Z. Coelho, Sérgio M. Vilas-Boas, Liliana P. Silva, Mónia A. R. Martins, João A.P. Coutinho, Olga Ferreira, Simão P. Pinho, "Methylimidazolium-based ionic liquids as separation agents in terpenes and fuel processes", I Encontro do Consórcio Montanha para o Conhecimento - Encontro Jovens Investigadores, EJI -STEAM, Bragança, Portugal, 2022. [AO]
[22] Gabriel Teixeira, Sérgio M. Vilas-Boas, Fábio R. Tentor, Mónia A. R. Martins, Juliana G. Sgorlon, João A. P. Coutinho, Olga Ferreira, Simão P. Pinho, "Ionic Liquids in the Fractionation of Terpenes and Terpenoids", 14º Encontro de Química Física, Coimbra, Portugal, 2021. [AP]
[21] Isabella W. Cordova, Sérgio M. Vilas-Boas, Priscilla S. Gaschi, João A. P. Coutinho, Simão P. Pinho, Olga Ferreira, "Partitioning and Solubility of Phenolic Compounds using the Abraham Solvation Model", 7th Portuguese Young Chemists Meeting, Bragança, Portugal, 2021. [AP]
[20] Mónia A. R. Martins, Liliana P. Silva, Emanuel A. Crespo, Dinis O. Abranches, Simão P. Pinho, João A. P. Coutinho, "Terpene-based Hydrophobic Eutectic Mixtures: Approaches and Perspectives", 4th Edition Path Spring Workshop, Aveiro, Portugal, 2019. [AP]
[19] Mónia A. R. Martins, Liliana P. Silva, Emanuel A. Crespo, Dinis O. Abranches, Simão P. Pinho, João A. P. Coutinho, "Terpene-based Hydrophobic Eutectic Mixtures: Approaches and Perspectives", Jornadas do CICECO 2019, Aveiro, Portugal, 2019. [AP]
[18] Sérgio M. Vilas-Boas, Luciano Fernandes, Olga Ferreira, Simão P. Pinho, "Studies on the Solubility of Phenolic Compounds in Water and Organic Solvents", V Encontro de Jovens Investigadores do Instituto Politécnico de Bragança, Bragança, Portugal, 2017. [AP]
[17] Liliana P. Silva, Mónia A. R. Martins, Vanessa Ferreira, Olga Ferreira, Simão P. Pinho, João A. P. Coutinho, "Experimental Approaches for the Determination of SLE of Eutectic and Deep Eutectic Mixtures", 2nd Path Spring Workshop, Aveiro, Portugal, 2017. [AO]
[16] Mónia A. R. Martins, Paula V. A. Pontes, Liliana P. Silva, Guilherme J. Máximo, Simão P. Pinho, Eduardo A. C. Batista, João A. P. Coutinho, "Tunable Hydrophobic Eutectic and Deep Eutectic Solvents based on Terpenes", 2nd Path Spring Workshop, Aveiro, Portugal, 2017. [AO]
[15] Liliana P. Silva, Mónia A. R. Martins, Olga Ferreira, Simão P. Pinho, João A. P. Coutinho, "Quaternary Ammonium-Based Deep Eutectic Solvents", IV Encontro de Jovens Investigadores do Instituto Politécnico de Bragança, Portugal, 2016. [AP]
[14] Liliana P. Silva, Mónia A. R. Martins, Olga Ferreira, Simão P. Pinho, João A. P. Coutinho, "Water Solubility of Terpenes and Terpenoids", IV Encontro de Jovens Investigadores do Instituto Politécnico de Bragança, Portugal, 2016. [AP]
[13] Paula A. V. Pontes, Mónia A. R. Martins, Guilherme J. Máximo, Eduardo C. Batista, Simão P. Pinho, João A. P. Coutinho, "Solid-Liquid Equilibria of Quaternary Ammonium Salts and Myristic Acid", XXV Congresso Brasileiro de Ciência e Tecnologia dos Alimentos, Gramado, Brasil, 2016. [AP]
[12] Mónia A. R. Martins, Urszula Domańska, Bernd Schröder, Simão P. Pinho, João A. P. Coutinho, "Evaluation of Ionic Liquids as Extractive Solvents of Terpenes and Terpenoids", Jornadas CICECO 2015, Aveiro, Portugal, 2015. [AP]
[11] Yoselyn Santos, Olga Ferreira, Simão P. Pinho, "Efeito de Sais na Solubilidade da Diglicina e N-Acetilglicina em Água", II Encontro de Jovens Investigadores do Instituto Politécnico de Bragança, Bragança, Portugal, 2014. [AP]
[10] Filipa Casimiro, Carla S. M. Pereira, Olga Ferreira, Simão P. Pinho, "Determinação Experimental do Equilíbrio Líquido-Vapor em Misturas com Relevância na Indústria das Biorrefinarias", II Encontro de Jovens Investigadores do Instituto Politécnico de Bragança, Bragança, Portugal, 2014. [AP]
[9] Mónica Gonçalves, Marlene Marafona, Simão P. Pinho, Olga Ferreira, "Estudos Experimentais sobre Solubilidade de Biomoléculas", II Encontro de Jovens Investigadores do Instituto Politécnico de Bragança, Bragança, Portugal, 2014. [AP]
[8] Carolina Mota, Olga Ferreira, Simão P. Pinho, "Volumes Molares Parciais de Aminoácidos em Soluções Aquosas de MgSO4 entre 278.15 e 308.15 K", II Encontro de Jovens Investigadores do Instituto Politécnico de Bragança, Bragança, Portugal, 2014. [AP]
[7] Imran Khan, Mohamed Taha, Paulo Ribeiro-Claro, Simão P. Pinho, João A. P. Coutinho, "Cationic Effect of Methyl Group on the Interactions between Imidazolium Chloride Ionic Liquids and Water", 9th National Conference on Thermodynamics of Chemical, Biological, Environmental and Non-Conventional Energy Systems, Gujarat, Índia, 2014. [AP]
[6] Imran Khan, Mohamed Taha, Simão P. Pinho, João A. P. Coutinho, "Study of the Interactions of Pyridinium, Pyrrolidinium or Piperidinium based Ionic liquids with Water: Infra-red Analysis and COSMO-RS Modeling", 9th National Conference on Thermodynamics of Chemical, Biological, Environmental and Non-Conventional Energy Systems, Gujarat, Índia, 2014. [AP]
[5] Olga Ferreira, Bernd Schröder, João A. P. Coutinho, Simão P. Pinho, "Solubility of Hesperetin in Mixed Solvents", 11º Encontro Nacional de Química Física, Porto, Portugal, 2013. [AP]
[4] Bernd Schröder, Mónia A. R. Martins, Simão P. Pinho, João A. P. Coutinho, "Physico-Chemical Property Prediction and Environmental Fate Modelling of N-acyl-acylchalcogenourea Derivatives", Jornadas CICECO 2013, Aveiro, Portugal, 2013. [AP]
[3] Luciana I. N. Tomé, Simão P. Pinho, Miguel Jorge, José R. B. Gomes, João A. P. Coutinho, "The Cation Effect on the Aqueous Solubility of Amino Acids in the Presence of Salts: Experimental and Molecular Dynamics Simulation Studies", Jornadas CICECO 2012, Aveiro, Portugal, 2012. [AO]
[2] Fátima L. Mota, Simão P. Pinho, António J. Queimada, Eugénia A. Macedo, "Phase Equilibria of Phenolic Compounds: Experimental and Modeling", XXI Encontro da Sociedade Portuguesa de Química, Porto, Portugal, 2008. [AO]
[1] Fátima L. Mota, António J. Queimada, Simão P. Pinho, Eugénia A. Macedo, "Solid-Liquid Equilibria of Some Pharmaceutical Compounds", XXI Encontro da Sociedade Portuguesa de Química, Porto, Portugal, 2008. [AP]
"""


ENTRY_PATTERN = re.compile(
    r'\[(\d+)\]\s+'
    r'(.+?),\s*"(.+?)"\s*,\s*'
    r'(.+?),\s*(\d{4})\.\s*'
    r'\[(\w+)\]',
    re.DOTALL
)


def parse_venue_parts(venue_raw):
    """Split 'Conference Name, City, Country' into components."""
    parts = [p.strip() for p in venue_raw.rsplit(',', 2)]
    if len(parts) == 3:
        return parts[0], parts[1], parts[2]
    elif len(parts) == 2:
        return parts[0], parts[1], ''
    return venue_raw.strip(), '', ''


def parse_entries(text, scope):
    entries = []
    for m in ENTRY_PATTERN.finditer(text):
        ref_num = int(m.group(1))
        authors = re.sub(r'\s+', ' ', m.group(2)).strip()
        title = re.sub(r'\s+', ' ', m.group(3)).strip()
        venue_raw = re.sub(r'\s+', ' ', m.group(4)).strip()
        year = m.group(5)
        pres_type = m.group(6)

        conference, city, country = parse_venue_parts(venue_raw)

        # Remove page refs like "p. 311-312,"
        conference = re.sub(r',?\s*p\.\s*\d+[-–]\d+', '', conference).strip()
        conference = re.sub(r'^Proc\.\s*', '', conference).strip()

        entries.append({
            'ref_num': ref_num,
            'authors': authors,
            'title': title,
            'conference': conference,
            'city': city,
            'country': country,
            'year': year,
            'presentation_type': pres_type,
            'scope': scope,
        })
    return entries


def main():
    conn = sqlite3.connect(DB_FILE)
    conn.execute("DROP TABLE IF EXISTS simoes")
    conn.execute("""
        CREATE TABLE simoes (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            ref_num             INTEGER,
            authors             TEXT,
            title               TEXT,
            conference          TEXT,
            city                TEXT,
            country             TEXT,
            year                TEXT,
            presentation_type   TEXT,
            scope               TEXT,
            status              TEXT DEFAULT 'pending',
            inserted_at         TEXT
        )
    """)

    intl = parse_entries(RAW_TEXT, 'international')
    natl = parse_entries(RAW_TEXT_NATIONAL, 'national')
    all_entries = intl + natl

    insert = conn.execute
    for e in all_entries:
        conn.execute(
            """INSERT INTO simoes
               (ref_num, authors, title, conference, city, country, year, presentation_type, scope)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (e['ref_num'], e['authors'], e['title'], e['conference'],
             e['city'], e['country'], e['year'], e['presentation_type'], e['scope']),
        )

    conn.commit()

    total = conn.execute("SELECT COUNT(*) FROM simoes").fetchone()[0]
    intl_count = conn.execute("SELECT COUNT(*) FROM simoes WHERE scope = 'international'").fetchone()[0]
    natl_count = conn.execute("SELECT COUNT(*) FROM simoes WHERE scope = 'national'").fetchone()[0]

    print(f"Tabela 'simoes' criada com {total} entradas:")
    print(f"  - {intl_count} conferências internacionais")
    print(f"  - {natl_count} conferências nacionais")
    print()

    sample = conn.execute("SELECT ref_num, title, conference, city, country, year, scope FROM simoes LIMIT 3").fetchall()
    for row in sample:
        print(f"  [{row[0]}] {row[1][:60]}...")
        print(f"       {row[2]}, {row[3]}, {row[4]}, {row[5]} ({row[6]})")
        print()

    conn.close()


if __name__ == "__main__":
    main()
