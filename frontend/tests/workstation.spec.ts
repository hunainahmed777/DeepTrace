import {test,expect} from '@playwright/test'
import {resolve} from 'node:path'
for(const [width,height] of [[1920,1080],[1440,900],[1366,768],[390,844]]){
 test('workspace at '+width,async({page})=>{
  const errors:string[]=[];page.on('pageerror',e=>errors.push(e.message))
  await page.setViewportSize({width,height});await page.goto('/')
  await expect(page.getByRole('heading',{name:'Frame scores'})).toBeVisible()
  await expect(page.getByRole('link',{name:'Export results'})).toHaveCount(0)
  expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(width)
  await page.screenshot({path:resolve('../docs/screenshots/analysis-'+width+'.png'),fullPage:true})
  await page.getByRole('button',{name:'New analysis'}).click()
  await page.getByLabel('Execution mode').selectOption('Multiprocessing')
  await expect(page.getByLabel('CPU processes')).toBeVisible()
  await expect(page.getByRole('button',{name:'Start analysis'})).toBeDisabled()
  await page.keyboard.press('Escape')
  await page.getByRole('button',{name:'Dataset',exact:true}).click()
  await expect(page.getByRole('button',{name:'Prepare dataset'})).toBeVisible()
  await page.getByRole('button',{name:'Benchmarks',exact:true}).click()
  await expect(page.getByLabel('Repetitions')).toHaveValue('3')
  await page.getByRole('button',{name:'Results',exact:true}).click()
  await expect(page.getByText('No saved runs yet.')).toBeVisible()
  expect(errors).toEqual([])
 })
}
