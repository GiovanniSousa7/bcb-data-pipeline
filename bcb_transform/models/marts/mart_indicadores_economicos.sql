with diarios as (

    select * from {{ ref('int_dolar_selic') }}

),

ipca as (

    select * from {{ ref('stg_ipca') }}

),

final as (

    select
        diarios.data_referencia,
        diarios.dolar_venda,
        diarios.selic_taxa,
        ipca.ipca_variacao_mensal

    from diarios
    left join ipca
        on date_trunc('month', diarios.data_referencia) = date_trunc('month', ipca.data_referencia)

)

select * from final
order by data_referencia
