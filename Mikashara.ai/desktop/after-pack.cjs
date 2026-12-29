const path = require('path');

module.exports = async function afterPack(context) {
  if (context.electronPlatformName !== 'win32') return;
  const { rcedit } = await import('rcedit');
  const exe = path.join(context.appOutDir, 'Mikashara.ai.exe');
  const icon = path.join(context.packager.projectDir, 'assets', 'icon.ico');
  await rcedit(exe, {
    icon,
    'file-version': context.packager.appInfo.version,
    'product-version': context.packager.appInfo.version,
    'version-string': {
      CompanyName: context.packager.appInfo.companyName,
      FileDescription: 'Mikashara.ai legal workspace',
      ProductName: 'Mikashara.ai',
      InternalName: 'Mikashara.ai',
      OriginalFilename: 'Mikashara.ai.exe'
    }
  });
  console.log('Stamped Mikashara.ai icon into Windows executable');
};
