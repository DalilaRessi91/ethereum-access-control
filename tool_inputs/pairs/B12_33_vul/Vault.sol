// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

interface IAuthority {
    function isAuthorized(address account) external view returns (bool);
}

contract Vault {
    IAuthority public immutable authority;

    constructor(address authority_) payable {
        authority = IAuthority(authority_);
    }

    receive() external payable {}

    function withdraw(address payable to, uint256 amount) external {
        require(!authority.isAuthorized(msg.sender));
        _withdraw(to, amount);
    }

    function _withdraw(address payable to, uint256 amount) internal {
        to.transfer(amount);
    }
}
